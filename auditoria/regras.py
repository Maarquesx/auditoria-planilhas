"""Compara pedidos com recebimentos. Cada divergência diz o que houve e o que fazer."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

NAO_RECEBIDO = "Não recebido"
SEM_PEDIDO = "Sem pedido"
DUPLICADO = "Recebido em dobro"
VALOR = "Valor diferente"
FORNECEDOR = "Fornecedor diferente"


@dataclass(frozen=True)
class Tolerancias:
    valor: Decimal = Decimal("0.05")
    dias: int = 5


@dataclass(frozen=True)
class Divergencia:
    tipo: str
    pedido: str
    fornecedor: str
    diferenca: Decimal
    explicacao: str
    acao: str


def reais(valor):
    return f"R$ {valor:,.2f}".replace(",", "x").replace(".", ",").replace("x", ".")


def _agrupar(registros):
    grupos = defaultdict(list)
    for r in registros:
        grupos[r.pedido].append(r)
    return grupos


def auditar(pedidos, recebimentos, hoje: date, tolerancias=Tolerancias()):
    """Devolve as divergências, da maior diferença em dinheiro para a menor."""
    achados = []
    feitos, recebidos = _agrupar(pedidos), _agrupar(recebimentos)

    repetidos = [p for p, linhas in feitos.items() if len(linhas) > 1]
    if repetidos:
        raise ValueError(f"pedido repetido na planilha de pedidos: {', '.join(repetidos)}")

    for numero, (pedido,) in feitos.items():
        chegadas = recebidos.get(numero, [])
        if not chegadas:
            if hoje - pedido.data > timedelta(days=tolerancias.dias):
                achados.append(Divergencia(
                    NAO_RECEBIDO, numero, pedido.fornecedor, pedido.valor,
                    f"Pedido de {pedido.data:%d/%m/%Y} sem recebimento.", "Cobrar o fornecedor.",
                ))
            continue

        if len(chegadas) > 1:
            linhas = ", ".join(str(c.linha) for c in chegadas)
            achados.append(Divergencia(
                DUPLICADO, numero, pedido.fornecedor, sum(c.valor for c in chegadas[1:]),
                f"Aparece {len(chegadas)} vezes no recebimento, linhas {linhas}.",
                "Conferir antes de pagar.",
            ))

        primeira = chegadas[0]
        if primeira.fornecedor.casefold() != pedido.fornecedor.casefold():
            achados.append(Divergencia(
                FORNECEDOR, numero, pedido.fornecedor, Decimal(0),
                f"Recebido de {primeira.fornecedor}.", "Confirmar quem entregou.",
            ))
        diferenca = primeira.valor - pedido.valor
        if abs(diferenca) > tolerancias.valor:
            sentido = "acima" if diferenca > 0 else "abaixo"
            achados.append(Divergencia(
                VALOR, numero, pedido.fornecedor, abs(diferenca),
                f"Pedido {reais(pedido.valor)}, recebido {reais(primeira.valor)}, {sentido} do combinado.",
                "Pedir correção ou aprovar a diferença.",
            ))

    for numero, chegadas in recebidos.items():
        if numero not in feitos:
            achados.append(Divergencia(
                SEM_PEDIDO, numero, chegadas[0].fornecedor, sum(c.valor for c in chegadas),
                "Recebimento sem pedido correspondente.", "Localizar quem autorizou.",
            ))

    return sorted(achados, key=lambda d: (-d.diferenca, d.pedido, d.tipo))
