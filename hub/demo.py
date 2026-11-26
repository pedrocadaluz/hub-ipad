from datetime import datetime, timedelta, timezone


SUPABASE_PROJECTS = ('projeto-principal', 'projeto-dev')


def demo_estado():
    now = datetime.now(timezone.utc).isoformat()
    return {
        'gerado_em': now,
        'pc': {'estado': 'ok', 'atualizado_em': now, 'valor': {
            'cpu': {'pct': 23, 'historico': [23] * 60},
            'memoria': {'pct': 61, 'usada_gb': 9.8, 'total_gb': 16.0},
            'internet': {'down_mbps': 18.4, 'up_mbps': 2.1, 'hist_down': [18] * 60, 'hist_up': [2] * 60},
            'disco': {'pct': 48}, 'bateria': {'pct': 87, 'carregando': True},
        }},
        'cotas': {'estado': 'ok', 'atualizado_em': now, 'valor': {
            'provedores': [
                {'id': 'claude', 'nome': 'Claude Code', 'plano': 'Max', 'rotulo': 'Janela de 5 h', 'pct': 62, 'estado': 'ok'},
                {'id': 'codex', 'nome': 'Codex', 'plano': 'Plus', 'rotulo': 'Janela de sessão', 'pct': 45, 'estado': 'ok'},
                {'id': 'antigravity', 'nome': 'Antigravity', 'plano': None, 'rotulo': 'Janela de sessão', 'pct': 12, 'estado': 'ok'},
            ], 'outras': {'rotulo': 'GPT, Gemini, Fable e outras'},
        }},
        'foco': {'estado': 'ok', 'atualizado_em': now, 'valor': {
            'titulo': 'Foco da semana: 23/11 (seg) a 29/11 (dom)',
            'semana': '23/11 a 29/11',
            'secoes': [
                {'titulo': 'Produto', 'itens': [
                    {'texto': 'Revisar fluxo de diagnóstico', 'subitens': ['Validar roteiro da demonstração']},
                    {'texto': 'Ajustar painel semanal', 'subitens': []},
                ]},
                {'titulo': 'Operação', 'itens': [
                    {'texto': 'Organizar conversas com produtores', 'subitens': ['Preparar perguntas sobre manejo']},
                ]},
            ],
        }},
        'servicos': {'estado': 'ok', 'atualizado_em': now, 'valor': [
            {'id': 'github', 'nome': 'GitHub', 'status': 'ok', 'resumo': '2 PRs abertos; CI verde'},
            {'id': 'render', 'nome': 'Render', 'status': 'ok', 'resumo': '3 serviços ativos'},
            {'id': 'vercel', 'nome': 'Vercel', 'status': 'ok', 'resumo': 'Deploy concluído'},
            {'id': 'supabase', 'nome': 'Supabase', 'status': 'erro', 'resumo': '1 aviso em 2 projetos'},
        ]},
    }


def demo_detalhe_cota(id):
    now = datetime.now(timezone.utc)
    nomes = {'claude': ('Claude Code', 'Max'), 'codex': ('Codex', 'Plus'), 'antigravity': ('Antigravity', None), 'outras': ('Outras cotas', None)}
    nome, plano = nomes[id]
    groups = [{'titulo': 'Limites do plano', 'itens': [
        {'nome': 'Sessão', 'pct': 62, 'reinicia_em': (now + timedelta(hours=4)).isoformat()},
        {'nome': 'Semanal', 'pct': 47, 'reinicia_em': (now + timedelta(days=1)).isoformat()},
    ]}]
    return {'id': id, 'nome': nome, 'plano': plano, 'grupos': groups}


def demo_detalhe_servico(id, projeto_ref=None):
    if id == 'github':
        return {'repos': [{'nome': 'loop-core', 'branch': 'main', 'ultimo_push_em': datetime.now(timezone.utc).isoformat(), 'prs_abertos': 2, 'ci': 'verde'}], 'prs': [{'titulo': 'Atualização de dependências', 'repo': 'loop-core', 'aberto_em': datetime.now(timezone.utc).isoformat(), 'ci': 'verde'}]}
    if id == 'render':
        return {'servicos': [{'nome': 'loop-api', 'estado': 'live', 'ultimo_deploy_em': datetime.now(timezone.utc).isoformat()}], 'deploys': [{'servico': 'loop-api', 'estado': 'succeeded', 'em': datetime.now(timezone.utc).isoformat()}], 'logs': ['Aplicação iniciada', 'Health check concluído'], 'logs_privados': False}
    if id == 'vercel':
        return {'deploys': [{'projeto': 'loop-web', 'estado': 'Ready', 'em': datetime.now(timezone.utc).isoformat()}], 'log_build': ['Build concluído', 'Deploy publicado'], 'logs_privados': False}
    if id == 'supabase':
        projetos = [
            {'ref': 'projeto-principal', 'nome': 'Projeto principal', 'status': 'erro'},
            {'ref': 'projeto-dev', 'nome': 'Projeto dev', 'status': 'ok'},
        ]
        selecionado = next((project for project in projetos if project['ref'] == projeto_ref), projetos[0])
        return {'projeto': selecionado['nome'], 'projeto_ref': selecionado['ref'], 'projetos_disponiveis': [{'ref': item['ref'], 'nome': item['nome']} for item in projetos], 'status': selecionado['status'], 'compute': 'Micro', 'ultima_migration': None, 'ultimo_backup': None, 'recursos': {'cpu_pct': 12, 'disco_pct': 18, 'ram_pct': 23, 'conexoes': [6, 60]}, 'servicos': {name: {'avisos': 0, 'erros': 0, 'serie': []} for name in ['postgres', 'edge_functions', 'auth', 'storage', 'realtime']}, 'avisos_seguranca': []}
