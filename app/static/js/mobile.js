/**
 * Painel do celular (Alpine.js).
 *
 * Abas: Cenas (live, gravacao, cenas, botoes do culto), Biblia, Musicas
 * (com o roteiro do culto) e Audio. A folha "Mais" junta as configuracoes:
 * telao (contagem e aviso), troca automatica de cena, botoes do culto,
 * programas do PC, tela de palco, Holyrics e historico das lives.
 */

// Nomes em portugues e siglas usuais, pela abreviacao (em ingles) que o
// Holyrics usa em bible_meta.json.
const LIVROS_PT = {
  Gen: ['Gênesis', 'Gn'], Exod: ['Êxodo', 'Êx'], Lev: ['Levítico', 'Lv'], Num: ['Números', 'Nm'],
  Deut: ['Deuteronômio', 'Dt'], Josh: ['Josué', 'Js'], Judg: ['Juízes', 'Jz'], Ruth: ['Rute', 'Rt'],
  '1Sam': ['1 Samuel', '1Sm'], '2Sam': ['2 Samuel', '2Sm'], '1Kgs': ['1 Reis', '1Rs'], '2Kgs': ['2 Reis', '2Rs'],
  '1Chr': ['1 Crônicas', '1Cr'], '2Chr': ['2 Crônicas', '2Cr'], Ezra: ['Esdras', 'Ed'], Neh: ['Neemias', 'Ne'],
  Esth: ['Ester', 'Et'], Job: ['Jó', 'Jó'], Ps: ['Salmos', 'Sl'], Prov: ['Provérbios', 'Pv'],
  Eccl: ['Eclesiastes', 'Ec'], Song: ['Cânticos', 'Ct'], Isa: ['Isaías', 'Is'], Jer: ['Jeremias', 'Jr'],
  Lam: ['Lamentações', 'Lm'], Ezek: ['Ezequiel', 'Ez'], Dan: ['Daniel', 'Dn'], Hos: ['Oséias', 'Os'],
  Joel: ['Joel', 'Jl'], Amos: ['Amós', 'Am'], Obad: ['Obadias', 'Ob'], Jonah: ['Jonas', 'Jn'],
  Mic: ['Miquéias', 'Mq'], Nah: ['Naum', 'Na'], Hab: ['Habacuque', 'Hc'], Zeph: ['Sofonias', 'Sf'],
  Hag: ['Ageu', 'Ag'], Zech: ['Zacarias', 'Zc'], Mal: ['Malaquias', 'Ml'], Matt: ['Mateus', 'Mt'],
  Mark: ['Marcos', 'Mc'], Luke: ['Lucas', 'Lc'], John: ['João', 'Jo'], Acts: ['Atos', 'At'],
  Rom: ['Romanos', 'Rm'], '1Cor': ['1 Coríntios', '1Co'], '2Cor': ['2 Coríntios', '2Co'],
  Gal: ['Gálatas', 'Gl'], Eph: ['Efésios', 'Ef'], Phil: ['Filipenses', 'Fp'], Col: ['Colossenses', 'Cl'],
  '1Thess': ['1 Tessalonicenses', '1Ts'], '2Thess': ['2 Tessalonicenses', '2Ts'], '1Tim': ['1 Timóteo', '1Tm'],
  '2Tim': ['2 Timóteo', '2Tm'], Titus: ['Tito', 'Tt'], Phlm: ['Filemom', 'Fm'], Heb: ['Hebreus', 'Hb'],
  Jas: ['Tiago', 'Tg'], '1Pet': ['1 Pedro', '1Pe'], '2Pet': ['2 Pedro', '2Pe'], '1John': ['1 João', '1Jo'],
  '2John': ['2 João', '2Jo'], '3John': ['3 João', '3Jo'], Jude: ['Judas', 'Jd'], Rev: ['Apocalipse', 'Ap'],
};

/** Minusculas, sem acento e sem espacos. */
function normalizar(t) {
  return String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/\s+/g, '');
}

/**
 * Entende referencias como "jo 3 16", "1co 13:4", "joão 3.16" ou "sl 23".
 * @returns {{livro: object, capitulo: number, versiculo: number|null}|null}
 */
function lerReferencia(texto, livros) {
  const m = String(texto || '').trim().match(/^([1-3]?\s*[a-zà-úç]+)\.?\s*(\d+)?(?:\s*[:.,\s]\s*(\d+))?\s*$/i);
  if (!m || !livros.length) return null;
  const cru = m[1].toLowerCase().replace(/\s+/g, '');
  const norm = normalizar(m[1]);
  const achar = (f) => livros.find(f);
  const livro =
    achar((b) => b.sigla.toLowerCase() === cru) ||
    achar((b) => normalizar(b.sigla) === norm) ||
    achar((b) => normalizar(b.nome) === norm) ||
    achar((b) => normalizar(b.nome).startsWith(norm)) ||
    achar((b) => normalizar(b.abbr) === norm);
  if (!livro) return null;
  const capitulo = m[2] ? parseInt(m[2], 10) : 1;
  const versiculo = m[3] ? parseInt(m[3], 10) : null;
  const cap = livro.chapters.find((c) => Number(c.chapter) === capitulo);
  if (!cap) return { livro, capitulo, versiculo, erro: `${livro.nome} não tem o capítulo ${capitulo}.` };
  if (versiculo && versiculo > Number(cap.verses)) {
    return { livro, capitulo, versiculo, erro: `${livro.nome} ${capitulo} tem ${cap.verses} versículos.` };
  }
  return { livro, capitulo, versiculo };
}

function mobileApp() {
  const inicial = window.__APP_INITIAL || {};

  return {
    aba: 'cenas',
    username: inicial.username || '',
    folha: null, // 'mais' | 'livros' | 'confirmar'
    toast: { visivel: false, texto: '', erro: false },
    _toastId: null,
    confirmacao: { texto: '', botao: '', acao: null },

    // ---------- OBS ----------
    obs: {
      connected: false, current_scene: null,
      recording: { active: false, timecode: '00:00:00' },
      streaming: { active: false, timecode: '00:00:00', kbps: 0, skipped_frames: 0, total_frames: 0, duration_ms: 0 },
      stats: { cpu: 0, fps: 0 },
    },
    _liveBase: { ms: 0, em: 0 },
    relogioLive: '00:00:00',
    cenas: [],
    audios: [],
    _volumeId: null,

    // ---------- automacao e culto ----------
    automacao: { ativo: false, cena_camera: '', cena_biblia: '', cena_letras: '', segundos: 10 },
    botoes: { inicio_cena: '', inicio_live: true, inicio_gravar: true, fim_cena: '', fim_live: true, fim_gravar: true },
    lives: [],
    programas: [],
    palcoLink: '',
    telao: { minutos: 5, horario: '', textoContagem: 'O culto começa em', aviso: '' },

    // ---------- Holyrics / Biblia ----------
    holy: {
      config: { host: 'localhost', port: 8091, token: '', is_configured: false },
      form: { host: 'localhost', port: 8091, token: '' },
      conectado: false,
      testeMsg: '', testeOk: false, mostrarToken: false,
      versoes: [], versao: '',
      livros: [],
      busca: '',
      livroBusca: '',
      livroEscolhido: null, // livro aberto no seletor de capitulos
      atual: { abbr: null, capitulo: null, versiculo: null }, // capitulo aberto
      noTelao: false,
      textos: {}, // {versiculo: texto} do capitulo aberto
      recentes: [],
      erro: '',
    },

    // ---------- Musicas e roteiro ----------
    musicas: { busca: '', resultados: [], carregando: false, aberta: null, slide: -1, erro: '', ok: null },
    roteiro: [],
    editandoRoteiro: false,

    // ---------- aviso de desligamento ----------
    proximoDesligamento: null,
    aviso: { visivel: false, id: null, acao: 'shutdown', quando: null, contagem: '', dispensados: [] },
    _avisoId: null,

    // ---------- tela acesa ----------
    telaAcesa: localStorage.getItem('telaAcesa') !== 'nao',
    _wakeLock: null,

    _timers: [],

    // ============================================================ inicio

    async init() {
      this.$watch('aba', (a) => this.aoTrocarAba(a));
      document.addEventListener('visibilitychange', () => {
        if (document.hidden) this.pararTimers();
        else { this.iniciarTimers(); this.ligarTelaAcesa(); }
      });
      // A tela acesa precisa de um toque do usuario para comecar.
      document.addEventListener('click', () => this.ligarTelaAcesa(), { once: true });
      await Promise.all([this.obsAtualizar(), this.carregarAutomacao(), this.holyCarregarBase()]);
      this.iniciarTimers();
    },

    iniciarTimers() {
      this.pararTimers();
      this.verDesligamento();
      this._timers = [
        setInterval(() => this.obsAtualizar(), 3000),
        setInterval(() => this.tickRelogio(), 1000),
        setInterval(() => this.verDesligamento(), 30000),
        setInterval(() => this.holyStatus(), 15000),
      ];
    },

    pararTimers() {
      this._timers.forEach(clearInterval);
      this._timers = [];
    },

    aoTrocarAba(a) {
      if (a === 'audio') this.audioCarregar();
      if (a === 'musicas') this.musicasEntrar();
      if (a === 'biblia') this.holyEntrar();
    },

    // ============================================================ utilidades

    avisar(texto, erro = false) {
      this.toast = { visivel: true, texto, erro };
      clearTimeout(this._toastId);
      this._toastId = setTimeout(() => (this.toast.visivel = false), erro ? 4000 : 2200);
    },

    vibrar() {
      if (navigator.vibrate) navigator.vibrate(12);
    },

    async api(url, opcoes = {}) {
      const o = { ...opcoes };
      if (o.json !== undefined) {
        o.body = JSON.stringify(o.json);
        o.headers = { 'Content-Type': 'application/json', ...(o.headers || {}) };
        delete o.json;
      }
      const res = await fetch(url, o);
      let dados = null;
      try { dados = await res.json(); } catch (e) { dados = null; }
      if (!res.ok) {
        const msg = (dados && (dados.detail || dados.message)) || `Erro ${res.status}`;
        throw new Error(typeof msg === 'string' ? msg : 'Erro');
      }
      return dados;
    },

    confirmar(texto, botao, acao) {
      this.confirmacao = { texto, botao, acao };
      this.folha = 'confirmar';
    },

    async confirmarSim() {
      const acao = this.confirmacao.acao;
      this.folha = null;
      if (acao) await acao();
    },

    async ligarTelaAcesa() {
      localStorage.setItem('telaAcesa', this.telaAcesa ? 'sim' : 'nao');
      const video = this.$refs.telaAcesa;
      if (!this.telaAcesa) {
        if (this._wakeLock) { try { await this._wakeLock.release(); } catch (e) {} this._wakeLock = null; }
        if (video) video.pause();
        return;
      }
      // Wake Lock so existe em https/localhost; no IP da rede usa o video mudo.
      if ('wakeLock' in navigator && window.isSecureContext) {
        try { this._wakeLock = await navigator.wakeLock.request('screen'); return; } catch (e) {}
      }
      if (video) { try { await video.play(); } catch (e) {} }
    },

    // ============================================================ OBS

    async obsAtualizar() {
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), 4000);
      try {
        const res = await fetch('/api/obs/status', { signal: ctrl.signal });
        if (res.ok) {
          const s = await res.json();
          this.obs = { ...this.obs, ...s };
          const st = s.streaming || {};
          this._liveBase = { ms: st.active ? st.duration_ms || 0 : 0, em: Date.now() };
          this.tickRelogio();
        }
      } catch (e) { /* offline */ }
      finally { clearTimeout(t); }
      if (this.obs.connected && (this.cenas.length === 0 || this.aba === 'cenas')) await this.obsCenas();
    },

    tickRelogio() {
      const st = this.obs.streaming || {};
      if (!st.active) { this.relogioLive = '00:00:00'; return; }
      const ms = this._liveBase.ms + (Date.now() - this._liveBase.em);
      const s = Math.floor(ms / 1000);
      const p = (n) => String(n).padStart(2, '0');
      this.relogioLive = `${p(Math.floor(s / 3600))}:${p(Math.floor((s % 3600) / 60))}:${p(s % 60)}`;
    },

    get noAr() { return !!(this.obs.streaming && this.obs.streaming.active); },
    get gravando() { return !!(this.obs.recording && this.obs.recording.active); },
    get cenasVisiveis() { return this.cenas.filter((c) => !c.hidden); },
    get nomesCenas() { return this.cenas.map((c) => c.name); },

    async obsCenas() {
      try {
        const d = await this.api('/api/obs/scenes');
        this.cenas = d.scenes || [];
        if (d.current) this.obs.current_scene = d.current;
      } catch (e) {}
    },

    async trocarCena(nome) {
      if (nome === this.obs.current_scene) return;
      this.vibrar();
      const anterior = this.obs.current_scene;
      this.obs.current_scene = nome;
      try { await this.api('/api/obs/scenes/activate', { method: 'POST', json: { name: nome } }); }
      catch (e) { this.obs.current_scene = anterior; this.avisar(e.message, true); }
    },

    alternarLive() {
      if (this.noAr) {
        this.confirmar('Encerrar a transmissão agora?', 'Encerrar live', () => this.live(false));
      } else {
        this.confirmar('Iniciar a transmissão agora?', 'Iniciar live', () => this.live(true));
      }
    },

    async live(ligar) {
      this.vibrar();
      try {
        await this.api(ligar ? '/api/obs/stream/start' : '/api/obs/stream/stop', { method: 'POST' });
        this.avisar(ligar ? 'Live iniciada' : 'Live encerrada');
      } catch (e) { this.avisar(e.message, true); }
      await this.obsAtualizar();
    },

    async alternarGravacao() {
      this.vibrar();
      try {
        await this.api('/api/obs/recording/toggle', { method: 'POST' });
      } catch (e) { this.avisar(e.message, true); }
      await this.obsAtualizar();
    },

    async atalho(tecla) {
      this.vibrar();
      try { await this.api('/api/obs/hotkey/trigger', { method: 'POST', json: { key: tecla } }); }
      catch (e) { this.avisar(e.message, true); }
    },

    comecarCulto() {
      this.confirmar(this.resumoBotao('inicio'), 'Começar culto', async () => {
        try {
          const r = await this.api('/api/culto/comecar', { method: 'POST' });
          this.avisar(r.feito.length ? 'Feito: ' + r.feito.join(', ') : 'Configure o botão em Mais');
        } catch (e) { this.avisar(e.message, true); }
        await this.obsAtualizar();
      });
    },

    encerrarCulto() {
      this.confirmar(this.resumoBotao('fim'), 'Encerrar culto', async () => {
        try {
          const r = await this.api('/api/culto/encerrar', { method: 'POST' });
          this.avisar(r.feito.length ? 'Feito: ' + r.feito.join(', ') : 'Configure o botão em Mais');
        } catch (e) { this.avisar(e.message, true); }
        await this.obsAtualizar();
      });
    },

    resumoBotao(lado) {
      const b = this.botoes;
      const partes = [];
      if (b[lado + '_cena']) partes.push(`cena "${b[lado + '_cena']}"`);
      if (b[lado + '_live']) partes.push(lado === 'inicio' ? 'iniciar a live' : 'encerrar a live');
      if (b[lado + '_gravar']) partes.push(lado === 'inicio' ? 'gravar' : 'parar a gravação');
      return partes.length ? 'Vai fazer: ' + partes.join(', ') + '.' : 'Nada configurado ainda (veja em Mais).';
    },

    // ============================================================ audio

    async audioCarregar() {
      if (!this.obs.connected) return;
      try { this.audios = (await this.api('/api/obs/audio/inputs')).inputs || []; } catch (e) {}
    },

    volume(nome, valor) {
      clearTimeout(this._volumeId);
      this._volumeId = setTimeout(() => {
        this.api('/api/obs/audio/volume', { method: 'PUT', json: { name: nome, volume_mul: parseFloat(valor) } })
          .catch((e) => this.avisar(e.message, true));
      }, 100);
    },

    async mudo(nome) {
      this.vibrar();
      try {
        const d = await this.api('/api/obs/audio/mute/toggle', { method: 'POST', json: { name: nome } });
        const a = this.audios.find((i) => i.name === nome);
        if (a) a.muted = d.muted;
      } catch (e) { this.avisar(e.message, true); }
    },

    // ============================================================ automacao, botoes, palco, programas

    async carregarAutomacao() {
      try {
        const [a, b, r] = await Promise.all([
          this.api('/api/culto/automacao'), this.api('/api/culto/botoes'), this.api('/api/culto/roteiro'),
        ]);
        this.automacao = a; this.botoes = b; this.roteiro = r;
      } catch (e) {}
    },

    async salvarAutomacao() {
      try {
        this.automacao = await this.api('/api/culto/automacao', { method: 'PUT', json: this.automacao });
        this.avisar(this.automacao.ativo ? 'Troca automática ligada' : 'Troca automática desligada');
      } catch (e) { this.avisar(e.message, true); }
    },

    async alternarAutomacao() {
      if (!this.automacao.ativo && !this.automacao.cena_camera) {
        this.automacao.ativo = false;
        this.avisar('Escolha as cenas em Mais › Troca automática', true);
        this.abrirMais();
        return;
      }
      this.automacao.ativo = !this.automacao.ativo;
      await this.salvarAutomacao();
    },

    async salvarBotoes() {
      try {
        this.botoes = await this.api('/api/culto/botoes', { method: 'PUT', json: this.botoes });
        this.avisar('Botões do culto salvos');
      } catch (e) { this.avisar(e.message, true); }
    },

    async abrirMais() {
      this.folha = 'mais';
      try {
        const [l, p, pal] = await Promise.all([
          this.api('/api/culto/lives'), this.api('/api/culto/programas'), this.api('/api/culto/palco'),
        ]);
        this.lives = l; this.programas = p; this.palcoLink = window.location.origin + pal.caminho;
      } catch (e) {}
      if (!this.cenas.length) this.obsCenas();
    },

    async copiarPalco() {
      try { await navigator.clipboard.writeText(this.palcoLink); this.avisar('Link copiado'); }
      catch (e) { this.avisar('Segure o link para copiar', true); }
    },

    async novaChavePalco() {
      try {
        const r = await this.api('/api/culto/palco/nova-chave', { method: 'POST' });
        this.palcoLink = window.location.origin + r.caminho;
        this.avisar('Link novo criado; o antigo parou de funcionar');
      } catch (e) { this.avisar(e.message, true); }
    },

    async abrirProgramas() {
      try {
        const r = await this.api('/api/culto/programas/abrir', { method: 'POST' });
        this.avisar(r.abertos.length ? 'Abrindo: ' + r.abertos.join(', ') : 'Nenhum programa abriu', !r.abertos.length);
      } catch (e) { this.avisar(e.message, true); }
    },

    duracao(s) {
      const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
      return h ? `${h}h${String(m).padStart(2, '0')}` : `${m} min`;
    },

    dataCurta(iso) {
      const d = new Date(iso);
      if (isNaN(d)) return iso || '';
      const p = (n) => String(n).padStart(2, '0');
      return `${p(d.getDate())}/${p(d.getMonth() + 1)} ${p(d.getHours())}:${p(d.getMinutes())}`;
    },

    // ============================================================ telao

    async contagem(minutos) {
      const corpo = minutos ? { minutos } : { horario: this.telao.horario };
      corpo.texto = this.telao.textoContagem;
      try {
        const r = await this.api('/api/holyrics/countdown', { method: 'POST', json: corpo });
        this.avisar(r.message, !r.ok);
      } catch (e) { this.avisar(e.message, true); }
    },

    async avisoTelao(mostrar) {
      try {
        const r = await this.api('/api/holyrics/aviso', { method: 'POST', json: { texto: this.telao.aviso, mostrar } });
        this.avisar(r.message, !r.ok);
      } catch (e) { this.avisar(e.message, true); }
    },

    // ============================================================ Holyrics: config e base

    async holyCarregarBase() {
      try {
        const c = await this.api('/api/holyrics/config');
        if (c.ok) { this.holy.config = c.data; this.holy.form = { host: c.data.host, port: c.data.port, token: c.data.token }; }
      } catch (e) {}
      try {
        const meta = (await this.api('/api/holyrics/meta')).data || [];
        this.holy.livros = meta.map((b) => {
          const [nome, sigla] = LIVROS_PT[b.abbr] || [b.book, b.abbr];
          return { abbr: b.abbr, nome, sigla, chapters: b.chapters };
        });
      } catch (e) {}
      if (this.holy.config.is_configured) this.holyStatus();
    },

    async holyStatus() {
      if (!this.holy.config.is_configured) { this.holy.conectado = false; return; }
      try {
        const r = await this.api('/api/holyrics/status');
        this.holy.conectado = !!(r.ok && r.data && r.data.status === 'ok');
      } catch (e) { this.holy.conectado = false; }
    },

    async holyEntrar() {
      if (!this.holy.config.is_configured) return;
      if (!this.holy.versoes.length) await this.holyVersoes();
      this.holyRecentes();
    },

    async holyVersoes() {
      try {
        const raw = (await this.api('/api/holyrics/versions')).data;
        const lista = Array.isArray(raw) ? raw : (raw && raw.versions) || [];
        this.holy.versoes = lista.map((v) => (typeof v === 'string'
          ? { id: v, nome: v }
          : { id: v.key || v.abbrev || v.id || '', nome: v.title || v.name || v.key || '' })).filter((v) => v.id);
        if (!this.holy.versoes.some((v) => v.id === this.holy.versao)) {
          const arc = this.holy.versoes.find((v) => String(v.id).toLowerCase() === 'pt_arc');
          this.holy.versao = arc ? arc.id : (this.holy.versoes[0] || {}).id || 'rc';
        }
      } catch (e) { if (!this.holy.versao) this.holy.versao = 'rc'; }
    },

    get siglaVersao() {
      return String(this.holy.versao || '').toUpperCase().replace('PT_', '');
    },

    async holyTestar() {
      this.holy.testeMsg = 'Testando...';
      try {
        const r = await this.api('/api/holyrics/test', { method: 'POST', json: this.holy.form });
        this.holy.testeOk = !!r.ok; this.holy.testeMsg = r.message || (r.ok ? 'OK' : 'Falhou');
      } catch (e) { this.holy.testeOk = false; this.holy.testeMsg = e.message; }
    },

    async holySalvar() {
      try {
        const r = await this.api('/api/holyrics/config', {
          method: 'PUT', json: { host: this.holy.form.host, port: parseInt(this.holy.form.port, 10), token: this.holy.form.token || '' },
        });
        this.holy.config = r.data;
        this.holy.testeOk = true; this.holy.testeMsg = 'Salvo';
        this.holy.versoes = [];
        await this.holyStatus();
        await this.holyEntrar();
      } catch (e) { this.holy.testeOk = false; this.holy.testeMsg = e.message; }
    },

    // ============================================================ Biblia

    get livrosFiltrados() {
      const q = normalizar(this.holy.livroBusca);
      if (!q) return this.holy.livros;
      return this.holy.livros.filter((b) => normalizar(b.nome).includes(q) || normalizar(b.sigla) === q);
    },

    get previa() {
      const t = this.holy.busca.trim();
      if (!t) return null;
      const r = lerReferencia(t, this.holy.livros);
      if (!r) return { erro: 'Não entendi. Ex.: jo 3 16, sl 23, 1co 13 4' };
      if (r.erro) return { erro: r.erro };
      return { texto: `${r.livro.nome} ${r.capitulo}${r.versiculo ? ':' + r.versiculo : ''}`, r };
    },

    get livroAtual() {
      return this.holy.livros.find((b) => b.abbr === this.holy.atual.abbr) || null;
    },

    get totalVersiculos() {
      const l = this.livroAtual;
      if (!l) return 0;
      const c = l.chapters.find((x) => Number(x.chapter) === Number(this.holy.atual.capitulo));
      return c ? Number(c.verses) : 0;
    },

    get referenciaAtual() {
      const l = this.livroAtual, a = this.holy.atual;
      if (!l) return '';
      return `${l.nome} ${a.capitulo}${a.versiculo ? ':' + a.versiculo : ''}`;
    },

    async buscarReferencia() {
      const p = this.previa;
      if (!p || p.erro) { if (p) this.avisar(p.erro, true); return; }
      const { livro, capitulo, versiculo } = p.r;
      await this.abrirCapitulo(livro.abbr, capitulo);
      this.holy.busca = '';
      if (versiculo) await this.projetarVersiculo(versiculo);
      if (document.activeElement) document.activeElement.blur();
    },

    escolherLivro(livro) {
      this.holy.livroEscolhido = livro;
    },

    async escolherCapitulo(cap) {
      const livro = this.holy.livroEscolhido;
      this.folha = null;
      this.holy.livroEscolhido = null;
      this.holy.livroBusca = '';
      await this.abrirCapitulo(livro.abbr, cap);
    },

    async abrirCapitulo(abbr, capitulo) {
      const mudou = abbr !== this.holy.atual.abbr || capitulo !== this.holy.atual.capitulo;
      this.holy.atual = { abbr, capitulo, versiculo: mudou ? null : this.holy.atual.versiculo };
      if (!mudou) return;
      this.holy.textos = {};
      if (!this.holy.versao) await this.holyVersoes();
      this.carregarTextos(abbr, capitulo); // sem esperar: projetar nao depende do texto
    },

    async carregarTextos(abbr, capitulo) {
      try {
        const url = `/api/holyrics/chapter?version=${encodeURIComponent(this.holy.versao || 'rc')}` +
          `&book=${encodeURIComponent(abbr)}&chapter=${capitulo}`;
        const r = await this.api(url);
        const a = this.holy.atual;
        if (r.ok && a.abbr === abbr && a.capitulo === capitulo) {
          const t = {};
          (r.data.verses || []).forEach((v) => { if (v.text) t[v.verse] = v.text; });
          this.holy.textos = t;
        }
      } catch (e) {}
    },

    async projetarVersiculo(n) {
      const a = this.holy.atual;
      if (!a.abbr || n < 1 || (this.totalVersiculos && n > this.totalVersiculos)) return;
      this.vibrar();
      this.holy.erro = '';
      const anterior = a.versiculo;
      this.holy.atual.versiculo = n;
      try {
        const r = await this.api('/api/holyrics/verse', {
          method: 'POST', json: { version: this.holy.versao || 'rc', book: a.abbr, chapter: a.capitulo, verse: n },
        });
        if (!r.ok) throw new Error(r.message || 'Falha ao projetar');
        this.holy.noTelao = true;
        this.holyRecentes();
      } catch (e) {
        this.holy.atual.versiculo = anterior;
        this.avisar(e.message, true);
      }
    },

    async tirarVersiculo() {
      this.vibrar();
      try {
        const r = await this.api('/api/holyrics/close', { method: 'POST' });
        if (!r.ok) throw new Error(r.message);
        this.holy.noTelao = false;
      } catch (e) { this.avisar(e.message, true); }
    },

    async holyRecentes() {
      try { this.holy.recentes = ((await this.api('/api/holyrics/recent')).data || []).slice(0, 6); } catch (e) {}
    },

    rotuloRecente(r) {
      const l = LIVROS_PT[r.book];
      return `${l ? l[1] : r.book} ${r.chapter}:${r.verse}`;
    },

    async repetirRecente(r) {
      if (r.version) this.holy.versao = r.version;
      await this.abrirCapitulo(r.book, Number(r.chapter));
      await this.projetarVersiculo(Number(r.verse));
    },

    // ============================================================ Musicas

    async musicasEntrar() {
      this.carregarRoteiro();
      if (this.musicas.ok === null) {
        try {
          const s = await this.api('/api/holyrics/songs/status');
          this.musicas.ok = !!(s.data && s.data.ok);
          this.musicas.erro = this.musicas.ok ? '' : (s.data && s.data.message) || 'Holyrics não conectado';
        } catch (e) { this.musicas.ok = false; }
      }
      if (this.musicas.ok && !this.musicas.resultados.length) this.buscarMusicas();
    },

    async buscarMusicas() {
      this.musicas.carregando = true;
      try {
        const r = await this.api('/api/holyrics/songs/search?q=' + encodeURIComponent(this.musicas.busca || ''));
        this.musicas.resultados = r.ok ? r.data || [] : [];
        this.musicas.erro = r.ok ? '' : r.message || 'Falha na busca';
      } catch (e) { this.musicas.erro = e.message; }
      finally { this.musicas.carregando = false; }
    },

    async abrirMusica(id) {
      try {
        const r = await this.api(`/api/holyrics/songs/${encodeURIComponent(id)}/slides`);
        this.musicas.aberta = r.data;
        this.musicas.slide = -1;
      } catch (e) { this.avisar(e.message, true); }
    },

    async projetarMusica() {
      if (!this.musicas.aberta) return;
      this.vibrar();
      this.musicas.slide = -1; // o Holyrics comeca pelo slide do titulo
      try { await this.api(`/api/holyrics/songs/${encodeURIComponent(this.musicas.aberta.id)}/show`, { method: 'POST' }); }
      catch (e) { this.avisar(e.message, true); }
    },

    async irSlide(i) {
      this.vibrar();
      this.musicas.slide = i;
      try { await this.api(`/api/holyrics/action/goto?index=${i + 1}`, { method: 'POST' }); }
      catch (e) { this.avisar(e.message, true); }
    },

    async slideAnterior() {
      this.vibrar();
      if (this.musicas.slide >= 0) this.musicas.slide -= 1;
      try { await this.api('/api/holyrics/action/previous', { method: 'POST' }); } catch (e) {}
    },

    async slideProximo() {
      this.vibrar();
      const total = this.musicas.aberta ? this.musicas.aberta.slides.length : 0;
      if (this.musicas.slide < total - 1) this.musicas.slide += 1;
      try { await this.api('/api/holyrics/action/next', { method: 'POST' }); } catch (e) {}
    },

    async tirarMusica() {
      this.vibrar();
      try { await this.api('/api/holyrics/songs/close', { method: 'POST' }); this.musicas.slide = -1; }
      catch (e) { this.avisar(e.message, true); }
    },

    // ============================================================ Roteiro

    async carregarRoteiro() {
      try { this.roteiro = await this.api('/api/culto/roteiro'); } catch (e) {}
    },

    async roteiroAdicionarMusica(m) {
      try {
        await this.api('/api/culto/roteiro', { method: 'POST', json: { tipo: 'musica', titulo: m.title, dados: { id: m.id } } });
        await this.carregarRoteiro();
        this.avisar('Adicionada ao roteiro');
      } catch (e) { this.avisar(e.message, true); }
    },

    async roteiroAdicionarVersiculo() {
      const a = this.holy.atual;
      if (!a.abbr) return;
      const titulo = `${this.livroAtual.sigla} ${a.capitulo}${a.versiculo ? ':' + a.versiculo : ''}`;
      try {
        await this.api('/api/culto/roteiro', {
          method: 'POST',
          json: { tipo: 'versiculo', titulo, dados: { book: a.abbr, chapter: a.capitulo, verse: a.versiculo || 1, version: this.holy.versao } },
        });
        await this.carregarRoteiro();
        this.avisar('Adicionado ao roteiro');
      } catch (e) { this.avisar(e.message, true); }
    },

    async abrirItemRoteiro(item) {
      if (this.editandoRoteiro) return;
      if (item.tipo === 'musica') {
        this.aba = 'musicas';
        await this.abrirMusica(item.dados.id);
      } else {
        this.aba = 'biblia';
        if (item.dados.version) this.holy.versao = item.dados.version;
        await this.abrirCapitulo(item.dados.book, Number(item.dados.chapter));
        await this.projetarVersiculo(Number(item.dados.verse));
      }
    },

    async moverItem(item, direcao) {
      try { this.roteiro = await this.api(`/api/culto/roteiro/${item.id}/mover?direcao=${direcao}`, { method: 'POST' }); }
      catch (e) { this.avisar(e.message, true); }
    },

    async removerItem(item) {
      try { this.roteiro = await this.api(`/api/culto/roteiro/${item.id}`, { method: 'DELETE' }); }
      catch (e) { this.avisar(e.message, true); }
    },

    limparRoteiro() {
      this.confirmar('Apagar todos os itens do roteiro?', 'Limpar roteiro', async () => {
        try { this.roteiro = await this.api('/api/culto/roteiro', { method: 'DELETE' }); this.editandoRoteiro = false; }
        catch (e) { this.avisar(e.message, true); }
      });
    },

    // ============================================================ desligamento

    async verDesligamento() {
      let lista = [];
      try { lista = await this.api('/api/shutdown'); } catch (e) { return; }
      const agora = Date.now();
      const futuros = lista
        .filter((s) => s.status === 'scheduled')
        .map((s) => ({ ...s, _ts: new Date(s.scheduled_for).getTime() }))
        .filter((s) => s._ts > agora)
        .sort((a, b) => a._ts - b._ts);
      this.proximoDesligamento = futuros[0] || null;
      const prox = futuros.find((s) => !this.aviso.dispensados.includes(s.id) && s._ts - agora <= 5 * 60000);
      if (!prox) { if (this.aviso.visivel) this.esconderAviso(); return; }
      if (this.aviso.visivel && this.aviso.id === prox.id) return;
      this.aviso = { ...this.aviso, visivel: true, id: prox.id, acao: prox.action, quando: prox.scheduled_for };
      this.tickAviso();
      clearInterval(this._avisoId);
      this._avisoId = setInterval(() => this.tickAviso(), 1000);
      this.bip();
    },

    horaCurta(iso) {
      const d = new Date(iso);
      return isNaN(d) ? '' : `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
    },

    tickAviso() {
      const falta = Math.max(0, new Date(this.aviso.quando).getTime() - Date.now());
      const s = Math.floor(falta / 1000);
      this.aviso.contagem = `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
      if (falta === 0) this.esconderAviso();
    },

    esconderAviso() {
      this.aviso.visivel = false;
      clearInterval(this._avisoId);
    },

    bip() {
      try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.frequency.value = 880;
        g.gain.setValueAtTime(0.15, ctx.currentTime);
        g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.6);
        o.connect(g).connect(ctx.destination);
        o.start(); o.stop(ctx.currentTime + 0.6);
      } catch (e) {}
    },

    async adiarDesligamento(min) {
      try { await this.api(`/api/shutdown/${this.aviso.id}/postpone?minutes=${min}`, { method: 'POST' }); this.esconderAviso(); this.verDesligamento(); }
      catch (e) { this.avisar(e.message, true); }
    },

    async cancelarDesligamento() {
      try { await this.api(`/api/shutdown/${this.aviso.id}/cancel`, { method: 'POST' }); this.esconderAviso(); this.verDesligamento(); }
      catch (e) { this.avisar(e.message, true); }
    },

    manterDesligamento() {
      this.aviso.dispensados.push(this.aviso.id);
      this.esconderAviso();
    },

    async sair() {
      await fetch('/api/auth/logout', { method: 'POST' });
      window.location.href = '/login?next=/mobile';
    },
  };
}
