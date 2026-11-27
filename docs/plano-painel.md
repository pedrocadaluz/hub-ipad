# Painel de controle local

Execução do brief aprovado, no worktree existente. Sem alterações em `web/` ou `hub/adapters/`.

1. TDD em `tests/test_controle.py`: trava mantida por descritor, identidade do processo, PID obsoleto, parada da árvore com prazo, inatividade zero, log rotativo e atalho em pasta temporária do repo.
2. Implementar `hub/controle.py`: estado sem carregar configuração ou segredos, comandos vinculados à instância, início destacado e atalhos.
3. Testar e implementar `hub/servico.py`, reutilizando a montagem de runtime de `hub/launcher.py`. Processar renovação do QR e parada; limpar estado no finally.
4. Janela fina em `hub/painel.py`, operações lentas em thread, atualização por polling, cores do brief. Fechar só a janela.
5. BATs com descoberta de Python e instalação assistida das dependências, atalhos PowerShell, ícone e README.
6. Suíte completa, revisão do diff, um ciclo manual real de serviço/painel, desligamento e conferência dos processos. Commit local em português e retorno via Maestri. Sem push.

Decisões: usar trava do sistema operacional em vez de existência de arquivo; arquivos de comando em vez de endpoint HTTP; iniciar serviço no login, sem abrir painel. Atalhos reais só quando o usuário executar os scripts, nunca durante esta validação.
