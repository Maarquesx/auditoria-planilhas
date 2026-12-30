"""Linha de comando: python -m auditoria exemplos/pedidos.csv exemplos/recebimentos.csv"""

import argparse
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from .leitura import PlanilhaInvalida, ler
from .regras import Tolerancias, auditar, reais
from .relatorio import montar_html, salvar_excel


def main(argumentos=None):
    opcoes = argparse.ArgumentParser(prog="auditoria", description=__doc__)
    opcoes.add_argument("pedidos", help="planilha de pedidos (.csv ou .xlsx)")
    opcoes.add_argument("recebimentos", help="planilha de recebimentos (.csv ou .xlsx)")
    opcoes.add_argument("--saida", default="saida", help="pasta dos relatórios")
    opcoes.add_argument("--hoje", type=date.fromisoformat, default=date.today(), help="data de referência, AAAA-MM-DD")
    opcoes.add_argument("--tolerancia-valor", type=Decimal, default=Tolerancias.valor, help="diferença aceita em reais")
    opcoes.add_argument("--tolerancia-dias", type=int, default=Tolerancias.dias, help="dias de espera pelo recebimento")
    args = opcoes.parse_args(argumentos)

    try:
        pedidos = ler(args.pedidos)
        achados = auditar(
            pedidos, ler(args.recebimentos), args.hoje, Tolerancias(args.tolerancia_valor, args.tolerancia_dias)
        )
    except (PlanilhaInvalida, ValueError, OSError) as erro:
        print(f"Não foi possível auditar: {erro}", file=sys.stderr)
        return 2

    pasta = Path(args.saida)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "auditoria.html").write_text(montar_html(achados, len(pedidos), args.hoje), encoding="utf-8")
    salvar_excel(achados, pasta / "auditoria.xlsx")

    print(f"{len(pedidos)} pedidos conferidos, {len(achados)} divergências")
    for a in achados:
        print(f"  {a.pedido:<8} {a.tipo:<22} {reais(a.diferenca):>14}  {a.acao}")
    print(f"Relatórios em {pasta}")
    return 1 if achados else 0


if __name__ == "__main__":
    raise SystemExit(main())
