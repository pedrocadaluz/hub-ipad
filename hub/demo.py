from datetime import datetime, timedelta, timezone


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
        'foco': {'estado': 'oculto', 'atualizado_em': now, 'valor': {'itens': []}},
        'servicos': {'estado': 'sem_dados', 'atualizado_em': now, 'valor': [
            {'id': sid, 'nome': name, 'status': 'sem_dados', 'resumo': 'SEM DADOS'}
            for sid, name in [('github', 'GitHub'), ('render', 'Render'), ('vercel', 'Vercel'), ('supabase', 'Supabase')]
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


def demo_detalhe_servico(id):
    if id == 'github':
        return {'repos': [{'nome': 'loop-core', 'branch': 'main', 'ultimo_push_em': datetime.now(timezone.utc).isoformat(), 'prs_abertos': 2, 'ci': 'verde'}], 'prs': [{'titulo': 'Atualização de dependências', 'repo': 'loop-core', 'aberto_em': datetime.now(timezone.utc).isoformat(), 'ci': 'verde'}]}
    if id == 'render':
        return {'servicos': [{'nome': 'loop-api', 'estado': 'sem_dados', 'ultimo_deploy_em': None}], 'deploys': [], 'logs': None, 'logs_privados': True}
    if id == 'vercel':
        return {'deploys': [], 'log_build': None, 'logs_privados': True}
    if id == 'supabase':
        return {'projeto': 'Projeto de demonstração', 'status': 'saudavel', 'compute': 'Micro', 'ultima_migration': None, 'ultimo_backup': None, 'recursos': {'cpu_pct': 12, 'disco_pct': 18, 'ram_pct': 23, 'conexoes': [6, 60]}, 'servicos': {name: {'avisos': 0, 'erros': 0, 'serie': []} for name in ['postgres', 'edge_functions', 'auth', 'storage', 'realtime']}, 'avisos_seguranca': []}
