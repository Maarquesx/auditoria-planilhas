"""Gera o relatório em HTML, para ler, e em Excel, para trabalhar."""

from collections import Counter
from html import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from .regras import reais

HTML = """<!doctype html><html lang="pt-br"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Auditoria de {data}</title><style>
body{{margin:0;background:#f4f6fa;color:#0f1b33;font:16px/1.5 "Segoe UI",system-ui,sans-serif}}
header{{background:#0b1736;color:#fff;padding:32px}} header p{{margin:4px 0 0;color:#c3cee6}}
h1{{font-size:28px;line-height:1.2;margin:0}} h2{{font-size:18px;margin:0 0 12px}}
header>div,main{{max-width:1080px;margin:auto}} main{{padding:32px}}
section{{background:#fff;border-radius:12px;padding:24px;margin-bottom:24px;overflow-x:auto}}
table{{width:100%;border-collapse:collapse}} th{{text-align:left;color:#55617a;font-size:14px;padding:0 16px 8px 0}}
td{{border-top:1px solid #dde3ee;padding:12px 16px 12px 0;vertical-align:top}}
.n+td,.n+th{{padding-left:24px}} .n{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}} small{{display:block;color:#55617a;font-size:14px}}
</style></head><body><header><div><h1>{titulo}</h1><p>{resumo}</p></div></header><main>{corpo}</main></body></html>"""


def montar_html(achados, conferidos, hoje):
    data = f"{hoje:%d/%m/%Y}"
    if not achados:
        titulo, corpo = "Tudo certo: nenhuma divergência", ""
    else:
        titulo = f"{len(achados)} " + ("divergência" if len(achados) == 1 else "divergências") + " para tratar"
        tipos = "".join(
            f'<tr><td>{escape(tipo)}</td><td class="n">{quantos}</td>'
            f'<td class="n">{reais(sum(a.diferenca for a in achados if a.tipo == tipo))}</td></tr>'
            for tipo, quantos in Counter(a.tipo for a in achados).most_common()
        )
        linhas = "".join(
            f"<tr><td><b>{escape(a.pedido)}</b><small>{escape(a.fornecedor)}</small></td>"
            f"<td>{escape(a.tipo)}<small>{escape(a.explicacao)}</small></td>"
            f'<td class="n">{reais(a.diferenca)}</td><td>{escape(a.acao)}</td></tr>'
            for a in achados
        )
        corpo = (
            "<section><h2>O que tratar, do maior valor para o menor</h2><table><thead><tr><th>Pedido</th>"
            f'<th>Divergência</th><th class="n">Diferença</th><th>O que fazer</th></tr></thead><tbody>{linhas}</tbody></table></section>'
            '<section><h2>Resumo por tipo</h2><table><thead><tr><th>Tipo</th><th class="n">Quantidade</th>'
            f'<th class="n">Diferença</th></tr></thead><tbody>{tipos}</tbody></table></section>'
        )
    resumo = f"{conferidos} pedidos conferidos em {data}."
    return HTML.format(data=data, titulo=titulo, resumo=resumo, corpo=corpo)


def salvar_excel(achados, caminho):
    livro = Workbook()
    aba = livro.active
    aba.title = "Divergências"
    aba.append(["Pedido", "Fornecedor", "Divergência", "Diferença", "Explicação", "O que fazer"])
    for celula in aba[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="0B1736")
    for numero, a in enumerate(achados, start=2):
        for coluna, valor in enumerate((a.pedido, a.fornecedor, a.tipo, a.diferenca, a.explicacao, a.acao), start=1):
            celula = aba.cell(numero, coluna, valor)
            if isinstance(valor, str):
                # Texto vindo da planilha nunca vira fórmula, mesmo que comece com "=".
                celula.data_type = "s"
                celula.quotePrefix = True
            celula.alignment = Alignment(vertical="top", wrap_text=True)
        aba.cell(numero, 4).number_format = "#,##0.00"
    for letra, largura in zip("ABCDEF", (12, 26, 22, 14, 52, 36)):
        aba.column_dimensions[letra].width = largura
    aba.freeze_panes = "A2"
    aba.auto_filter.ref = aba.dimensions
    livro.save(caminho)
