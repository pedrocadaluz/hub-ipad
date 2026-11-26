/**
 * Funções de formatação de datas, números e textos do Hub iPad
 * Compatível com Safari 15.6 (sem Array.at, sem Intl complexo dependente de runtime)
 */

/**
 * Converte data ISO ou string em texto legível de reinício de cota
 * Exemplos: "Redefine em 4 horas", "Redefine amanhã", "Redefinindo agora", "Redefine em 7 dias"
 */
export function textoReinicio(iso) {
  if (!iso) return 'Redefinição contínua';

  const dataAlvo = new Date(iso);
  if (isNaN(dataAlvo.getTime())) {
    return 'Redefine em breve';
  }

  const agora = new Date();
  const diffMs = dataAlvo.getTime() - agora.getTime();

  // Menos de 1 minuto ou já passou
  if (diffMs <= 60 * 1000) {
    return 'Redefinindo agora';
  }

  const diffMinutos = Math.round(diffMs / (60 * 1000));
  const diffHoras = Math.floor(diffMinutos / 60);
  const minutosRestantes = diffMinutos % 60;
  const diffDias = Math.floor(diffHoras / 24);

  // Mesmo dia ou menos de 24h
  if (diffHoras < 24) {
    // Se cruzar a meia-noite (dia do mês diferente)
    if (dataAlvo.getDate() !== agora.getDate() && diffHoras >= 6) {
      return 'Redefine amanhã';
    }

    if (diffHoras === 0) {
      return `Redefine em ${diffMinutos} min`;
    }

    if (minutosRestantes > 0 && diffHoras < 6) {
      return `Redefine em ${diffHoras} h ${minutosRestantes} min`;
    }

    return `Redefine em ${diffHoras} ${diffHoras === 1 ? 'hora' : 'horas'}`;
  }

  // Mais de 24h
  if (diffDias === 1) {
    return 'Redefine amanhã';
  }

  return `Redefine em ${diffDias} dias`;
}

/**
 * Trunca textos longos adicionando reticências
 */
export function truncarTexto(texto, limite = 28) {
  if (!texto) return '';
  if (texto.length <= limite) return texto;
  return texto.slice(0, limite).trim() + '...';
}

/**
 * Formata números com algarismos tabulares e vírgula decimal brasileira
 */
export function formatarNumero(num, casasDecimais = 1) {
  if (num === null || num === undefined || isNaN(num)) return '0';
  return Number(num).toFixed(casasDecimais).replace('.', ',');
}

/**
 * Formata duração em segundos para string legível (ex: 72s -> "1 min 12 s")
 */
export function formatarDuracao(segundos) {
  const s = Math.max(0, Math.round(Number(segundos) || 0));
  if (s < 60) return `${s} s`;
  const m = Math.floor(s / 60);
  const rest = s % 60;
  return rest > 0 ? `${m} min ${rest} s` : `${m} min`;
}
