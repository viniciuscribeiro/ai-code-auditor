# Revisão coordenada — 12/12/2026

## Evidência executada

- `20` testes Python aprovados; saída em `coordinator-tests.txt`.
- Build TypeScript/Vite executado pela frente responsável; logs locais no diretório docs.
- Auditoria Python de dependências travadas: zero vulnerabilidades conhecidas encontradas no momento da consulta (`dependency-audit.json`).
- Bandit sobre backends: zero findings finais; gerador pseudoaleatório do mercado usado exclusivamente para dados sintéticos, com justificativa explícita.
- Varredura de padrões de segredos: nenhum valor correspondente encontrado na revisão coordenada. Isso não prova ausência absoluta de segredos.
- Licenças verificadas: código original MIT, fontes sintéticas declaradas, nenhum peso/modelo privado incluído.

## Operação no navegador

Exemplo Python produziu três achados, detalhe e plano de remediação. Consulta OSV real para requests 2.19.1 apresentou dez advisories. Histórico persistido e interface sem erros de console na verificação final.

Verificação interativa realizada via browser automation no Chromium local. Não confundir com execução automatizada do suite Playwright: os resultados deste último ficam no GitHub Actions após publicação.

## Correções verificadas

Fechamento SQLite explícito; versões vulneráveis substituídas; contratos externos e falhas GitHub/OSV/Ollama tratados; scope de importação persistido.

## Limites da validação

Docker não disponível no ambiente; receita não executada. Nenhum serviço pago contratado. Modelos externos opcionais não foram carregados; mocks validam contratos, não precisão/inferência neural real. TestClient emite aviso de depreciação de httpx, sem falha de testes. Esta revisão é direcionada ao demonstrador local e não uma certificação de produção.

## Demonstração visual

`demo-trace.json` contém fatos extraídos de chamadas reais às APIs locais; `site/demo.gif` é a renderização offline desses fatos. Não representa captura do frontend nem backend hospedado. As interfaces também foram inspecionadas separadamente no navegador.
