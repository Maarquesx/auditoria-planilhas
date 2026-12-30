"""Lê CSV ou Excel e devolve registros validados, apontando a linha de cada problema."""

import csv
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl import load_workbook

COLUNAS = ("pedido", "fornecedor", "valor", "data")


class PlanilhaInvalida(Exception):
    """A planilha não pode ser auditada. A mensagem diz o arquivo, a linha e o motivo."""


@dataclass(frozen=True)
class Registro:
    pedido: str
    fornecedor: str
    valor: Decimal
    data: date
    linha: int


def _linhas(arquivo):
    if arquivo.suffix.lower() == ".xlsx":
        pasta = load_workbook(arquivo, read_only=True, data_only=True)
        try:
            yield from pasta.active.iter_rows(values_only=True)
        finally:
            pasta.close()
    elif arquivo.suffix.lower() == ".csv":
        with open(arquivo, encoding="utf-8-sig", newline="") as f:
            yield from csv.reader(f, delimiter=";")
    else:
        raise PlanilhaInvalida(f"{arquivo.name}: use .csv ou .xlsx")


def _valor(bruto):
    if isinstance(bruto, str):
        bruto = bruto.strip()
        if "," in bruto:
            bruto = bruto.replace(".", "").replace(",", ".")
    valor = Decimal(str(bruto))
    if not valor.is_finite():
        raise InvalidOperation
    return valor.quantize(Decimal("0.01"))


def _data(bruta):
    if isinstance(bruta, datetime):
        return bruta.date()
    if isinstance(bruta, date):
        return bruta
    return datetime.strptime(str(bruta).strip(), "%d/%m/%Y").date()


def ler(caminho):
    arquivo = Path(caminho)
    linhas = _linhas(arquivo)
    titulos = [str(t or "").strip().lower() for t in next(linhas, [])]
    faltam = [c for c in COLUNAS if c not in titulos]
    if faltam:
        raise PlanilhaInvalida(f"{arquivo.name}: faltam as colunas {', '.join(faltam)}")
    posicao = {c: titulos.index(c) for c in COLUNAS}

    registros = []
    for numero, linha in enumerate(linhas, start=2):
        if not any(str(c or "").strip() for c in linha):
            continue
        try:
            pedido = str(linha[posicao["pedido"]] or "").strip()
            if not pedido:
                raise ValueError
            registros.append(
                Registro(
                    pedido,
                    str(linha[posicao["fornecedor"]] or "").strip(),
                    _valor(linha[posicao["valor"]]),
                    _data(linha[posicao["data"]]),
                    numero,
                )
            )
        except (IndexError, ValueError, InvalidOperation):
            raise PlanilhaInvalida(f"{arquivo.name}, linha {numero}: pedido, valor ou data inválido") from None
    return registros
