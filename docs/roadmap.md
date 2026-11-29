# Roadmap — ML Data Lab

Desenvolvimento incremental em oito fases. Uma fase só é concluída quando seus critérios
de aceite são **verificados**, e a fase seguinte só começa com autorização explícita.
O estado detalhado de cada fase fica em [progress.md](progress.md).

Legenda: `[x]` verificado · `[ ]` pendente.

## Fase 01 — Fundação do projeto

Estrutura do monorepo e ambiente de desenvolvimento.

- [x] Inspecionar o repositório e definir versões compatíveis ([ADR 0002](adr/0002-matriz-de-versoes.md))
- [x] Configurar uv Workspace
- [x] Inicializar FastAPI e Angular
- [x] Configurar PostgreSQL e Redis
- [x] Dockerfiles e Docker Compose
- [x] Variáveis de ambiente e healthcheck
- [x] Documentação inicial

Critérios de aceite:

- [x] Docker Compose inicia os serviços previstos para a etapa
- [x] FastAPI responde ao healthcheck
- [x] Swagger acessível
- [x] Angular inicia corretamente
- [x] Angular consome o healthcheck do backend
- [x] PostgreSQL e Redis acessíveis pelo backend
- [x] Dependências registradas
- [x] README com instruções de execução

## Fase 02 — Banco de dados

Modelo relacional, SQLAlchemy, sessões e transações, Alembic, entidades, repositories,
services iniciais e endpoints de pessoas.

- [x] Banco criado por migrações
- [x] Foreign Keys e constraints funcionando
- [x] Operações de persistência testadas
- [x] API consulta registros
- [x] Modelo relacional documentado

## Fase 03 — Dataset

Carga e inspeção do FEBRL 1, vínculos conhecidos, notebooks exploratórios, normalização,
persistência dos cadastros, geração de pares candidatos e separação treino/validação/teste.

- [ ] Dataset disponível localmente
- [ ] Importação reproduzível
- [ ] Cadastros no PostgreSQL
- [ ] Vínculos conhecidos preservados
- [ ] Separação dos conjuntos validada
- [ ] Nenhum vazamento de identidade entre os conjuntos
- [ ] Análise exploratória documentada

## Fase 04 — Machine Learning

Features, labels, baseline (regressão logística), MLP (TensorFlow/Keras), avaliação,
comparação, threshold pela validação, persistência e inferência reutilizável.

- [ ] Pipeline executável
- [ ] Treinamento reproduzível
- [ ] Modelo salvo em `.keras` e recarregado com sucesso
- [ ] Inferência funcional
- [ ] Precision, Recall, F1-score, PR-AUC e matriz de confusão calculados
- [ ] Comparação com o baseline documentada
- [ ] Limitações experimentais registradas

## Fase 05 — Celery

Celery com Redis, worker, Flower, tarefas de treinamento e inferência, status dos jobs,
tratamento de falhas e idempotência.

- [ ] Treinamento executado pelo worker
- [ ] FastAPI não bloqueia durante o treinamento
- [ ] Status dos jobs persistido
- [ ] Modelo produzido pelo worker
- [ ] Falhas registradas corretamente
- [ ] Flower exibe as tarefas
- [ ] Reexecuções não geram resultados duplicados

## Fase 06 — API de recomendações

Endpoints de datasets, treinamento, modelos, análises, recomendações, feedback e dashboard.

- [ ] Análise solicitada pela API
- [ ] Modelo treinado selecionável
- [ ] Recomendações persistidas e consultáveis
- [ ] Feedback registrado
- [ ] Nenhum cadastro alterado automaticamente
- [ ] Fluxo completo testável pelo Swagger

## Fase 07 — Angular

Layout com navegação lateral, services HTTP, dashboard, datasets, pessoas, treinamento,
análises, recomendações, feedback, polling de jobs e tratamento de erros.

- [ ] Todas as telas acessíveis
- [ ] Consumo da API real
- [ ] Importar dataset, solicitar e acompanhar treinamento
- [ ] Métricas reais apresentadas
- [ ] Solicitar análises e visualizar recomendações
- [ ] Feedback persistido no backend
- [ ] Build do Angular com sucesso

## Fase 08 — Qualidade e documentação

Revisão de arquitetura e código, Ruff, Pyright, Pytest, testes e build do frontend,
testes de integração, validação do Compose, dependências e documentação final.

- [ ] Testes executados e resultados registrados
- [ ] Build funcional
- [ ] Ambiente reproduzível
- [ ] Documentação atualizada
- [ ] Fluxo completo validado
- [ ] Nenhum segredo versionado
- [ ] MVP executável por outro desenvolvedor a partir do README
