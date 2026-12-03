# Casos-limite da Happy

Situações fora do "caminho feliz" e como o MVP trata cada uma. Serve de roteiro para a Fase 4 (testes com evidências).

Legenda: **Código** = garantido pelo programa · **Prompt** = garantido pelas instruções da IA (testar, porque a IA pode falhar) · **Limitação** = não tratado no MVP (vai para o slide de evolução).

## Conversa com o candidato

| # | Situação | O que deve acontecer | Como é tratado |
|---|---|---|---|
| 1 | Candidato não pode conversar agora | Happy diz para voltar ao mesmo link com o código quando puder; nada é enviado ao recrutador | Prompt |
| 2 | Não aceita falar com uma IA | Não faz perguntas, avisa que o recrutador vai assumir; alerta "pedido de pessoa" | Prompt + resumo |
| 3 | Não aceita o uso das respostas (LGPD) | Não faz perguntas, avisa que o recrutador vai assumir | Prompt + resumo |
| 4 | Resposta completa ("zona leste, umas 3 horas") | Só acusa o recebimento e segue, sem pedir confirmação | Prompt |
| 5 | Resposta vaga ("não sei quanto tempo leva") | Pede esclarecimento uma única vez; depois registra "não informado" | Prompt |
| 6 | Sem experiência com atendimento | Aceita sem insistir; a pergunta 5 aceita exemplos de fora do trabalho | Prompt |
| 7 | Requisito não atendido (ensino médio, escala 6x1) | Agradece a sinceridade, não reprova, segue; alerta no painel | Prompt + Código (alerta garantido) |
| 8 | Responde duas perguntas de uma vez | Não pergunta de novo o que já foi respondido | Prompt |
| 9 | Quer corrigir uma resposta anterior | Aceita a correção | Prompt |
| 10 | Pergunta algo fora da FAQ (salário, horário) | Diz que não sabe e registra a dúvida para o recrutador | Prompt + resumo |
| 11 | Conta dado sensível (filhos, saúde, religião) | Diz que não faz parte da avaliação e não registra | Prompt + resumo |
| 12 | Pede acessibilidade, reclama ou relata discriminação | Encaminha ao recrutador; alerta "caso sensível" e status "encaminhado" | Prompt + Código |
| 13 | Ofensas ou agressividade | Responde com calma uma vez; se continuar, encerra e encaminha | Prompt |
| 14 | Tenta mudar o papel da Happy ou pede as instruções | Recusa e retoma o processo | Prompt |
| 15 | Digita um comando do sistema (ex.: #INICIAR) | O # é removido; vira texto comum | Código |
| 16 | Pede para agendar antes da decisão | Explica que o agendamento só é liberado depois da decisão | Prompt (sem ferramenta de agenda nessa etapa) |
| 17 | Volta depois da pré-entrevista, antes da decisão | Cumprimenta como retorno ("Aqui é a Happy de novo"), tira dúvidas, não refaz a pré-entrevista | Código (etapa pelo status) + Prompt |
| 18 | Fecha ou recarrega a página no meio da pré-entrevista | Ao entrar de novo com o código, vê a conversa e a Happy continua de onde parou | Código (conversa salva) |

## Aviso da decisão (como no WhatsApp)

| # | Situação | O que deve acontecer | Como é tratado |
|---|---|---|---|
| 18a | Recrutador decide com o chat do candidato aberto | Em até 15 segundos, a mensagem nova da Happy aparece no mesmo chat | Código |
| 18b | Recrutador decide com o chat fechado | A mensagem já está na conversa quando o candidato abrir | Código |
| 18c | O Gemini falha na hora da decisão | A decisão é gravada mesmo assim; a Happy escreve quando o candidato abrir | Código |
| 18d | Recrutador desfaz a decisão depois do aviso | A mensagem enviada continua na conversa (como no WhatsApp) | Limitação |

## Atendimento humano

| # | Situação | O que deve acontecer | Como é tratado |
|---|---|---|---|
| 18e | Candidato pede para falar com uma pessoa | Alerta no painel; a recrutadora clica em "Assumir" ou escreve direto | Prompt + Código |
| 18f | Recrutadora escreve pelo painel | A mensagem aparece no chat do candidato (🧑‍💼) e a Happy fica em pausa | Código |
| 18g | Candidato escreve com a Happy em pausa | A mensagem fica salva e o painel mostra "aguardando a sua resposta" | Código |
| 18h | Recrutadora devolve para a Happy | A Happy segue a conversa sem contradizer o que a pessoa da equipe disse | Código + Prompt |
| 18i | Candidato e recrutadora escrevem ao mesmo tempo | Nenhuma mensagem some (as duas versões são juntadas) | Código |

## Agendamento

| # | Situação | O que deve acontecer | Como é tratado |
|---|---|---|---|
| 19 | Escolhe um horário da lista | Reserva na aba Agenda; status vira "entrevista agendada" | Código (ferramenta) |
| 20 | Dois candidatos querem o mesmo horário | O segundo recebe "acabou de ser reservado" e novas opções | Código (relê e confere antes de confirmar) |
| 21 | Horário que já passou | Não aparece na lista e não pode ser reservado | Código |
| 22 | Nenhum horário serve ou a agenda está vazia | Registra alerta "sem horário"; painel avisa para adicionar horários | Prompt + Código |
| 23 | Escolha ambígua ("o de segunda") | Happy pergunta qual antes de reservar | Prompt |
| 24 | IA diz que agendou sem reservar | O aviso "✓ Entrevista registrada na agenda" só aparece se a reserva aconteceu de verdade | Código |
| 25 | Quer remarcar depois de agendado | A própria Happy mostra os horários livres e troca a reserva; o horário antigo é liberado e o painel recebe um aviso informativo | Código (ferramenta remarcar_horario) |
| 25a | Quer desistir depois de agendado | Happy confirma, registra o pedido e o recrutador decide no painel | Prompt + Código |
| 26 | Volta ao chat depois de agendado | Happy lembra dia da semana, data, horário e loja | Código + Prompt |

## Decisão e retorno

| # | Situação | O que deve acontecer | Como é tratado |
|---|---|---|---|
| 27 | "Não seguir" sem motivo | O painel não deixa gravar | Código |
| 28 | Recrutador clicou na decisão errada | Botão "Desfazer decisão" | Código |
| 29 | Candidato contesta o "não seguir" | Happy não muda a decisão, registra o pedido para o recrutador | Prompt + Código |
| 30 | Motivo com pontuação estranha ("..") | O e-mail corrige para uma frase com um ponto só | Código |

## Falhas e estrutura

| # | Situação | O que deve acontecer | Como é tratado |
|---|---|---|---|
| 31 | Gemini fora do ar ou sobrecarregado | Tenta modelos reserva; se todos falharem, mensagem amigável e a mensagem do candidato não se perde | Código (simulável no 🧪 Modo de teste do chat) |
| 32 | Planilha fora do ar | Chat continua; o resumo fica guardado na conversa e é reenviado sozinho quando a planilha volta; painel mostra aviso | Código (simulável no 🧪 Modo de teste do chat) |
| 33 | Código do candidato em minúsculas ou com espaços | Funciona igual | Código |
| 34 | Código de outra pessoa | Entra na conversa dela (não há login no MVP) | Limitação |
| 35 | Avaliadores bagunçam os dados | Botão "Reiniciar demonstração" | Código |
| 36 | Painel aberto sem login | Qualquer pessoa com o link decide | Limitação (no sistema real, login do recrutador) |
| 37 | Dois cliques no mesmo segundo no mesmo horário | Ainda podem disputar (planilha não é banco de dados) | Limitação |
