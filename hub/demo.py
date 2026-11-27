from datetime import datetime, timedelta, timezone


import json
from pathlib import Path


SUPABASE_PROJECTS = ('projeto-principal', 'projeto-dev')
_GITHUB_DEMO_ROWS = (
    ('demo/portal-corretor', False, 12), ('demo/app-cliente', True, 180),
    ('demo/crm-backend', True, 1440), ('demo/site-institucional', False, 5760),
    ('demo/hub', True, 5), ('demo/gateway-pagamento', True, 8640),
    ('demo/documentos-pdf', False, 10080), ('demo/analytics-worker', True, 20160),
    ('demo/landing-vendas', False, 30240), ('demo/contratos-api', True, 43200),
    ('demo/notificacoes-bot', False, 86400), ('demo/design-tokens', False, 129600),
)


def demo_github_catalogo():
    now = datetime.now(timezone.utc)
    repos = [
        {'nome': name, 'privado': private, 'ultimo_push_em': (now - timedelta(minutes=minutes)).isoformat()}
        for name, private, minutes in _GITHUB_DEMO_ROWS
    ]
    return sorted(repos, key=lambda repo: repo['ultimo_push_em'], reverse=True)


def demo_github_lista(selecao=None):
    repos = demo_github_catalogo()
    selecionados = {repo['nome'] for repo in repos[:5]} if selecao is None else set(selecao)
    return {
        'repos': [{**repo, 'selecionado': repo['nome'] in selecionados} for repo in repos],
        'total': len(repos),
        'limite_selecao': 30,
    }


def _fixture_prisma(nome):
    path = Path(__file__).resolve().parent.parent / 'web' / 'demo' / f'{nome}.json'
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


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
                {'id': 'claude', 'nome': 'Claude Code', 'plano': 'Max', 'rotulo': 'Sess\u00e3o', 'pct': 6, 'reinicia_em': (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat(), 'estado': 'ok'},
                {'id': 'codex', 'nome': 'Codex', 'plano': 'Plus', 'rotulo': 'Sess\u00e3o', 'pct': 35, 'reinicia_em': (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat(), 'estado': 'ok'},
                {'id': 'antigravity', 'nome': 'Antigravity', 'plano': None, 'rotulo': 'Sess\u00e3o \u00b7 Gemini', 'pct': 12, 'reinicia_em': None, 'estado': 'ok'},
            ], 'outras': {'rotulo': 'GPT, Gemini, Fable e outras', 'total': 3},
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
    reset_5h = (now + timedelta(hours=4)).isoformat()
    reset_day = (now + timedelta(days=1)).isoformat()
    providers = {
        'claude': {'id': 'claude', 'nome': 'Claude Code', 'plano': 'Max', 'estado': 'ok', 'grupos': [
            {'titulo': 'Limites do plano', 'itens': [{'nome': 'Sess\u00e3o', 'pct': 6, 'reinicia_em': reset_5h}, {'nome': 'Semanal', 'pct': 48, 'reinicia_em': reset_day}]},
            {'titulo': 'Fable', 'itens': [{'nome': 'Semanal', 'pct': 5, 'reinicia_em': reset_day}]},
        ]},
        'codex': {'id': 'codex', 'nome': 'Codex', 'plano': 'Plus', 'estado': 'ok', 'grupos': [
            {'titulo': 'Limites do plano', 'itens': [{'nome': 'Sess\u00e3o', 'pct': 35, 'reinicia_em': reset_5h}, {'nome': 'Semanal', 'pct': 22, 'reinicia_em': reset_day}]},
            {'titulo': 'GPT extra', 'itens': [{'nome': 'Semanal', 'pct': 4, 'reinicia_em': reset_day}]},
        ]},
        'antigravity': {'id': 'antigravity', 'nome': 'Antigravity', 'plano': None, 'estado': 'ok', 'grupos': [
            {'titulo': 'Modelos Gemini', 'itens': [{'nome': 'Sess\u00e3o', 'pct': 12, 'reinicia_em': None}, {'nome': 'Semanal', 'pct': 30, 'reinicia_em': reset_day}]},
            {'titulo': 'Modelos Claude e GPT', 'itens': [{'nome': 'Semanal', 'pct': 8, 'reinicia_em': reset_day}]},
        ]},
    }
    if id == 'outras':
        extra_groups = []
        for provider_id in ('claude', 'codex', 'antigravity'):
            provider = providers[provider_id]
            for group in provider['grupos'][1:]:
                extra_groups.append({'titulo': f"{provider['nome']} \u00b7 {group['titulo']}", 'itens': group['itens']})
        return {'id': 'outras', 'nome': 'Outras cotas', 'estado': 'ok' if extra_groups else 'sem_dados', 'grupos': extra_groups}
    return providers[id]


def demo_detalhe_servico(id, projeto_ref=None, github_selection=None):
    if id == 'github':
        fixture = _fixture_prisma('github')
        if fixture:
            if github_selection is not None:
                selecionados = set(github_selection)
                existentes = {repo['nome']: repo for repo in fixture['repos']}
                fixture['repos'] = []
                for catalogo in demo_github_catalogo():
                    if catalogo['nome'] not in selecionados:
                        continue
                    nome = catalogo['nome'].rsplit('/', 1)[-1]
                    fixture['repos'].append(existentes.get(nome, {
                        'nome': nome, 'branch': 'main', 'ultimo_push_em': catalogo['ultimo_push_em'],
                        'prs_abertos': 0, 'ci': 'sem',
                    }))
                nomes_detalhe = {repo['nome'] for repo in fixture['repos']}
                fixture['prs'] = [pr for pr in fixture['prs'] if pr['repo'] in nomes_detalhe]
            return fixture
        return {'repos': [{'nome': 'loop-core', 'branch': 'main', 'ultimo_push_em': datetime.now(timezone.utc).isoformat(), 'prs_abertos': 2, 'ci': 'verde'}], 'prs': [{'titulo': 'Atualização de dependências', 'repo': 'loop-core', 'aberto_em': datetime.now(timezone.utc).isoformat(), 'ci': 'verde'}]}
    if id == 'render':
        fixture = _fixture_prisma('render')
        if fixture:
            return fixture
        return {'servicos': [{'nome': 'loop-api', 'estado': 'live', 'ultimo_deploy_em': datetime.now(timezone.utc).isoformat()}], 'deploys': [{'servico': 'loop-api', 'estado': 'succeeded', 'em': datetime.now(timezone.utc).isoformat()}], 'logs': ['Aplicação iniciada', 'Health check concluído'], 'logs_privados': False}
    if id == 'vercel':
        fixture = _fixture_prisma('vercel')
        if fixture:
            return fixture
        return {'deploys': [{'projeto': 'loop-web', 'estado': 'Ready', 'em': datetime.now(timezone.utc).isoformat()}], 'log_build': ['Build concluído', 'Deploy publicado'], 'logs_privados': False}
    if id == 'supabase':
        projetos = [
            {'ref': 'projeto-principal', 'nome': 'Projeto principal', 'status': 'erro'},
            {'ref': 'projeto-dev', 'nome': 'Projeto dev', 'status': 'ok'},
        ]
        selecionado = next((project for project in projetos if project['ref'] == projeto_ref), projetos[0])
        return {'projeto': selecionado['nome'], 'projeto_ref': selecionado['ref'], 'projetos_disponiveis': [{'ref': item['ref'], 'nome': item['nome']} for item in projetos], 'status': selecionado['status'], 'compute': 'Micro', 'ultima_migration': None, 'ultimo_backup': None, 'recursos': {'cpu_pct': 12, 'disco_pct': 18, 'ram_pct': 23, 'conexoes': [6, 60]}, 'servicos': {name: {'avisos': 0, 'erros': 0, 'serie': []} for name in ['postgres', 'edge_functions', 'auth', 'storage', 'realtime']}, 'avisos_seguranca': []}
