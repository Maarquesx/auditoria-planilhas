import contextlib
import io
import tempfile
import unittest
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook, load_workbook

from auditoria.__main__ import main
from auditoria.leitura import PlanilhaInvalida, Registro, ler
from auditoria.regras import DUPLICADO, FORNECEDOR, NAO_RECEBIDO, SEM_PEDIDO, VALOR, auditar
from auditoria.relatorio import montar_html, salvar_excel

EXEMPLOS = Path(__file__).parent.parent / "exemplos"
HOJE = date(2026, 3, 16)


def registro(pedido="P-1", valor="100.00", fornecedor="Loja Exemplo", dia=1):
    return Registro(pedido, fornecedor, Decimal(valor), date(2026, 3, dia), 2)


class ComPasta(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)

    def csv(self, texto):
        arquivo = self.pasta / "teste.csv"
        arquivo.write_text(texto, encoding="utf-8")
        return arquivo


class TesteRegras(unittest.TestCase):
    def tipos(self, pedidos, recebimentos):
        return [a.tipo for a in auditar(pedidos, recebimentos, HOJE)]

    def test_exemplo_encontra_cada_tipo_uma_vez(self):
        achados = auditar(ler(EXEMPLOS / "pedidos.csv"), ler(EXEMPLOS / "recebimentos.csv"), HOJE)
        self.assertEqual(
            [(a.pedido, a.tipo) for a in achados],
            [("P-105", NAO_RECEBIDO), ("P-103", DUPLICADO), ("P-900", SEM_PEDIDO), ("P-102", VALOR), ("P-106", FORNECEDOR)],
        )

    def test_igual_nao_gera_alerta(self):
        self.assertEqual(self.tipos([registro()], [registro()]), [])

    def test_tolerancia_de_valor(self):
        self.assertEqual(self.tipos([registro()], [registro(valor="100.05")]), [])
        self.assertEqual(self.tipos([registro()], [registro(valor="100.06")]), [VALOR])

    def test_pedido_recente_ainda_pode_chegar(self):
        self.assertEqual(self.tipos([registro(dia=11)], []), [])
        self.assertEqual(self.tipos([registro(dia=10)], []), [NAO_RECEBIDO])

    def test_duplicado_nao_esconde_valor_errado(self):
        recebidos = [registro(valor="150.00"), registro(valor="150.00")]
        self.assertCountEqual(self.tipos([registro()], recebidos), [DUPLICADO, VALOR])

    def test_pedido_repetido_na_origem_interrompe(self):
        with self.assertRaisesRegex(ValueError, "pedido repetido"):
            auditar([registro(), registro()], [], HOJE)


class TesteLeitura(ComPasta):
    def test_csv_e_excel_dao_o_mesmo_resultado(self):
        livro = Workbook()
        livro.active.append(["pedido", "fornecedor", "valor", "data"])
        livro.active.append(["P-1", "Loja Exemplo", 1250.5, datetime(2026, 3, 1)])
        livro.save(self.pasta / "teste.xlsx")
        texto = "pedido;fornecedor;valor;data\nP-1;Loja Exemplo;1.250,50;01/03/2026\n"
        self.assertEqual(ler(self.csv(texto)), ler(self.pasta / "teste.xlsx"))

    def test_diz_a_linha_do_problema(self):
        texto = "pedido;fornecedor;valor;data\nP-1;A;10,00;01/03/2026\nP-2;B;dez;01/03/2026\n"
        with self.assertRaisesRegex(PlanilhaInvalida, "linha 3"):
            ler(self.csv(texto))

    def test_diz_a_coluna_que_falta(self):
        with self.assertRaisesRegex(PlanilhaInvalida, "faltam as colunas valor, data"):
            ler(self.csv("pedido;fornecedor\n"))


class TesteRelatorio(ComPasta):
    def test_texto_da_planilha_nao_vira_html_nem_formula(self):
        achados = auditar([], [registro(fornecedor="=1+1<script>")], HOJE)
        self.assertNotIn("<script>", montar_html(achados, 0, HOJE))
        salvar_excel(achados, self.pasta / "r.xlsx")
        celula = load_workbook(self.pasta / "r.xlsx").active["B2"]
        self.assertEqual((celula.value, celula.data_type), ("=1+1<script>", "s"))

    def test_sem_divergencia_diz_que_esta_tudo_certo(self):
        self.assertIn("Tudo certo", montar_html([], 3, HOJE))

    def test_linha_de_comando(self):
        argumentos = [str(EXEMPLOS / "pedidos.csv"), str(EXEMPLOS / "recebimentos.csv")]
        argumentos += ["--saida", str(self.pasta), "--hoje", "2026-03-16"]
        with contextlib.redirect_stdout(io.StringIO()) as tela:
            self.assertEqual(main(argumentos), 1)
        self.assertIn("8 pedidos conferidos, 5 divergências", tela.getvalue())
        self.assertTrue((self.pasta / "auditoria.html").exists())
        self.assertTrue((self.pasta / "auditoria.xlsx").exists())


if __name__ == "__main__":
    unittest.main()
