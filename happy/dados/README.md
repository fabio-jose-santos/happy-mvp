# Módulo Dados (`happy/dados/`)

Tudo o que lê e grava na **planilha do Google Sheets**, que faz o papel dos sistemas da Ri Happy no MVP. Não fala com a IA nem com as telas.

| Arquivo | Aba | O que faz |
|---|---|---|
| `conexao.py` | — | Abre a planilha com a conta robô e transforma qualquer falha do Google em `PlanilhaIndisponivel` |
| `candidatos.py` | Candidatos | Buscar candidato e mudar o status |
| `agenda.py` | Agenda | Listar horários livres, reservar, remarcar, cancelar, adicionar e remover horários |
| `resumos.py` | Resumos e Alertas | Salvar o resumo, gravar a decisão do recrutador, registrar e resolver alertas |
| `conversas.py` | Conversas | Salvar e carregar a conversa de cada candidato e quem está atendendo (Happy ou pessoa) |
| `planilha.py` | todas | A classe `Planilha`, que junta todas as partes, e o "Reiniciar demonstração" |

Quem usa só precisa de um objeto: `planilha.reservar_horario(...)`, `planilha.salvar_resumo(...)` etc. Cada função mora no arquivo da sua aba.

As colunas de cada aba estão descritas no topo de cada arquivo. Se mudar uma coluna na planilha, ajuste o arquivo da aba e rode os testes.
