# Contribuindo com o AgroPrescrição Offline

Obrigado pelo interesse em contribuir! Este projeto é mantido por Kauê Cerqueira Martins Campos e aceita contribuições da comunidade.

## Como contribuir

1. **Abra uma issue** antes de mudanças grandes, descrevendo o problema ou a proposta.
2. **Faça um fork** e crie uma branch a partir de `main`:
   `git checkout -b feat/minha-melhoria`
3. **Escreva testes** para o comportamento novo ou alterado (`pytest`).
4. **Rode a suíte completa** antes de enviar:
   ```bash
   pip install -e ".[dev]"
   ruff check src tests
   pytest -q
   agroprescricao demo --out /tmp/saida-demo
   ```
5. **Envie um pull request** com descrição clara do que mudou e por quê.

## Padrões

- **Idioma:** o projeto é em português (pt-BR) — código, comentários, mensagens e documentação. Termos técnicos consagrados (NDVI, waypoint, MAVLink) mantêm o nome original.
- **Estilo de código:** Python 3.10+, type hints nos módulos do núcleo, `ruff` (linha de até 88 caracteres).
- **Testes:** toda função nova do núcleo precisa de teste. Testes não fazem requisições de rede — use `unittest.mock`.
- **Commits:** mensagens claras em português, no imperativo ("Adiciona exportação DJI", "Corrige cálculo de área").
- **Honestidade:** nunca afirme como pronto o que é roadmap; nunca invente números de economia, benchmarks ou validações. Se algo não foi testado em campo, diga isso no PR e na documentação.

## O que ajuda mais agora

- Validação em campo real (drone + agrônomo) e relatos de uso.
- Calibração de prescrição por cultura e estádio.
- Máscara de nuvens na seleção de cenas Sentinel-2.
- Tradução da documentação para outros idiomas.
- Correções de bugs e melhorias de acessibilidade do web app.

## Código de conduta

Ao participar, você concorda com o [Código de Conduta](CODE_OF_CONDUCT.md). Seja respeitoso e construtivo.
