"""Roda a mesma bateria do `eval_acuracia.py` em duas ou mais refs do git, várias rodadas, e compara.

Cada ref roda numa worktree temporária com o próprio código, mas com o mesmo dataset e o mesmo banco.

Uso (de Adito/app):
    python scripts/comparar_acuracia.py --refs development HEAD --rodadas 3
    python scripts/comparar_acuracia.py --refs development HEAD --rodadas 3 --no-judge
"""
from __future__ import annotations

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = APP_DIR.parents[1]


def rodar(ref: str, rodadas: int, args) -> list[dict]:
    with tempfile.TemporaryDirectory(prefix="adito-cmp-") as tmp:
        wt = Path(tmp) / "wt"
        subprocess.run(["git", "-C", REPO_DIR, "worktree", "add", "--detach", "-q", wt, ref], check=True)
        try:
            relatorios = []
            for i in range(1, rodadas + 1):
                out = args.out_dir / ref.replace("/", "_") / f"rodada-{i}"
                cmd = [sys.executable, wt / "Adito/app/scripts/eval_acuracia.py", "--dataset", args.dataset,
                       "--banco", args.banco, "--out-dir", out, "--no-fail"]
                if args.no_judge:
                    cmd.append("--no-judge")
                print(f"→ {ref} rodada {i}/{rodadas}")
                subprocess.run(cmd, check=True, cwd=wt / "Adito/app")
                relatorios.append(json.loads((out / "eval_acuracia_report.json").read_text(encoding="utf-8")))
            return relatorios
        finally:
            subprocess.run(["git", "-C", REPO_DIR, "worktree", "remove", "--force", wt], check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refs", nargs="+", default=["development", "HEAD"])
    parser.add_argument("--rodadas", type=int, default=3)
    parser.add_argument("--dataset", type=Path, default=APP_DIR / "scripts" / "eval_dataset.json")
    parser.add_argument("--banco", type=Path, default=APP_DIR / "data" / "dados.db")
    parser.add_argument("--out-dir", type=Path, default=APP_DIR / "data" / "reports" / "comparativo")
    parser.add_argument("--no-judge", action="store_true")
    args = parser.parse_args()
    args.dataset, args.banco, args.out_dir = args.dataset.resolve(), args.banco.resolve(), args.out_dir.resolve()

    # As worktrees não têm .env; a chave vem do checkout atual.
    for env in (APP_DIR / ".env", APP_DIR / "backend" / ".env", REPO_DIR / ".env"):
        if env.is_file():
            load_dotenv(env, override=False)

    resultados = {ref: rodar(ref, args.rodadas, args) for ref in args.refs}

    linhas = ["# Comparativo de acurácia", "", f"Rodadas por ref: {args.rodadas}", "",
              "| Ref | Aprovação média | Execution Accuracy média | Latência p50 média (ms) |", "|---|---|---|---|"]
    for ref, rels in resultados.items():
        linhas.append(
            f"| `{ref}` | {statistics.mean(r['overall_pass_rate'] for r in rels):.1f}% "
            f"| {statistics.mean(r['execution_accuracy_rate'] for r in rels):.1f}% "
            f"| {statistics.mean(r['latency_ms']['p50'] for r in rels):.0f} |"
        )
    ids = [c["id"] for c in next(iter(resultados.values()))[0]["cases"]]
    linhas += ["", "Acertos por caso (rodadas aprovadas / total):", "",
               "| Caso | " + " | ".join(f"`{r}`" for r in resultados) + " |", "|---" * (len(resultados) + 1) + "|"]
    for cid in ids:
        celulas = []
        for rels in resultados.values():
            ok = sum(c["overall_passed"] for r in rels for c in r["cases"] if c["id"] == cid)
            celulas.append(f"{ok}/{len(rels)}")
        linhas.append(f"| `{cid}` | " + " | ".join(celulas) + " |")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    md = args.out_dir / "comparativo.md"
    md.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    print(f"\nSalvo em {md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
