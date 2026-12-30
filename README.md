# Auditoria de planilhas

Compara pedidos com recebimentos e entrega **só o que precisa de atenção**, do maior valor para o menor, com a ação sugerida.

![Relatório com cinco divergências, valores e o que fazer em cada uma](docs/relatorio.png)

**Python · openpyxl · CSV e Excel · relatório em HTML e Excel**

## O que ele resolve

Conferir duas planilhas linha por linha é lento, e a diferença que importa se perde no meio das que não importam. A auditoria faz a comparação inteira e devolve uma lista curta e ordenada.

| Encontra | Exemplo | Sugere |
|---|---|---|
| **Não recebido** | Pedido antigo sem entrega | Cobrar o fornecedor |
| **Recebido em dobro** | Mesmo pedido em duas linhas | Conferir antes de pagar |
| **Valor diferente** | Recebido acima do combinado | Pedir correção ou aprovar |
| **Fornecedor diferente** | Entregue por outra empresa | Confirmar quem entregou |
| **Sem pedido** | Recebimento sem origem | Localizar quem autorizou |

## Decisões de projeto

- **Tolerâncias configuráveis.** Centavos de arredondamento e pedidos recentes não viram alerta falso.
- **Dinheiro em `Decimal`.** Sem erro de arredondamento de ponto flutuante.
- **Mensagem que resolve.** Se a planilha tem um problema, o programa diz o arquivo e a linha.
- **Pronto para agendar.** O código de saída informa se houve divergência.

## Como rodar

Python 3.11 ou mais novo.

```
python -m pip install -r requirements.txt
python -m auditoria exemplos/pedidos.csv exemplos/recebimentos.csv --hoje 2026-03-16
```

Os relatórios ficam na pasta `saida`. Opções: `--tolerancia-valor`, `--tolerancia-dias` e `--saida`.

## Testes

```
python -m unittest
```

São 12 testes, cobrindo cada tipo de divergência, os limites das tolerâncias e planilhas com problema.

## Segurança e dados

- Texto vindo da planilha nunca vira fórmula no Excel nem código no HTML.
- Os arquivos são lidos e gravados só no computador; nada é enviado para fora.
- Projeto autoral, escrito do zero para demonstração. Todos os dados são inventados.
