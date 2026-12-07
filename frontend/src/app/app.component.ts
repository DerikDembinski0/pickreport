import { Component, inject, OnDestroy } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DatePipe } from '@angular/common';
import { ApiService, Ocorrencia } from './api.service';

type Tela = 'login' | 'registro' | 'lista';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [FormsModule, DatePipe],
  template: `
  <header class="top">
    <div class="logo">Pick<span>Report</span></div>
    @if (nome) { <div class="meta">{{ nome }} <button class="link" (click)="sair()">Sair</button></div> }
  </header>

  @switch (tela) {
    @case ('login') {
      <main class="c">
        <h1>Entrar</h1>
        <label for="m">Matrícula</label><input id="m" [(ngModel)]="matricula" autocomplete="username">
        <label for="s">Senha</label><input id="s" type="password" [(ngModel)]="senha" autocomplete="current-password">
        <button class="go" (click)="entrar()">Entrar</button>
        @if (erro) { <p class="erro" role="alert">⚠️ {{ erro }}</p> }
      </main>
    }
    @case ('registro') {
      <main class="c">
        <h1>Registrar problema</h1>
        <label for="loc">Código do local (QR code da prateleira)</label>
        <input id="loc" [(ngModel)]="codigo" placeholder="Ex.: BK-20-A-01" (focus)="iniciar()">
        <p class="lbl">Qual é o problema?</p>
        <div class="tipos" role="radiogroup" aria-label="Tipo de problema">
          @for (t of tipos; track t.v) {
            <button class="t {{t.c}}" [class.sel]="tipo===t.v" role="radio" [attr.aria-checked]="tipo===t.v" (click)="tipo=t.v; iniciar()">
              <span aria-hidden="true">{{ t.i }}</span> {{ t.n }} @if (tipo===t.v) { ✓ }
            </button>
          }
        </div>
        <label for="obs">Observação (opcional)</label>
        <input id="obs" [(ngModel)]="obs" maxlength="200">
        <button class="go" [disabled]="!codigo || !tipo" (click)="enviar()">Enviar ➜</button>
        @if (ok) { <p class="ok" role="status">✅ {{ ok }}</p> }
        @if (erro) { <p class="erro" role="alert">⚠️ {{ erro }}</p> }
      </main>
    }
    @case ('lista') {
      <main class="c">
        <h1>Ocorrências abertas ({{ lista.length }})</h1>
        <p class="nota">Mais antigas primeiro · atualiza a cada 30 s</p>
        @for (o of lista; track o.id_ocorrencia) {
          <article class="card {{ classe(o.tipo) }}">
            <div class="tx"><div class="loc">{{ o.codigo_local }}</div>
              {{ icone(o.tipo) }} <b>{{ nomeTipo(o.tipo) }}</b><br>{{ o.picker }} · {{ o.criada_em | date:'HH:mm' }}
              @if (o.observacao) { <br><i>{{ o.observacao }}</i> }
            </div>
            <button class="ok-btn" (click)="resolver(o)">✓ Resolvido</button>
          </article>
        } @empty { <p class="ok">Nenhuma ocorrência aberta 🎉</p> }
      </main>
    }
  }`,
  styles: [`
    :host{display:block;max-width:480px;margin:0 auto;font-family:'Atkinson Hyperlegible',Arial,sans-serif;color:#1b1f24}
    .top{background:#0b3d6e;color:#fff;padding:14px 16px;display:flex;justify-content:space-between;align-items:center}
    .logo{font-weight:800;font-size:20px}.logo span{color:#ffb547}.meta{font-size:15px}
    .link{background:none;border:1px solid #fff;color:#fff;border-radius:8px;padding:4px 8px;margin-left:6px}
    .c{padding:16px;display:flex;flex-direction:column;gap:8px}
    h1{font-size:22px;margin:0 0 6px}
    label,.lbl{font-weight:700;font-size:16px;margin:6px 0 0}
    input{font-size:18px;padding:12px;border:2px solid #9aa5b1;border-radius:10px}
    .tipos{display:flex;flex-direction:column;gap:8px}
    .t{min-height:56px;font-size:19px;font-weight:800;text-align:left;border-radius:12px;background:#fff;border:3px solid;padding:10px}
    .fal{border-color:#c25e00;color:#8a4300}.dan{border-color:#c0172b;color:#9b0f20}.lug{border-color:#1c5fb8;color:#134a91}
    .sel{background:#e6efff;box-shadow:0 0 0 3px #1c5fb8 inset}
    .go{min-height:56px;background:#0a7d32;color:#fff;border:0;border-radius:12px;font-size:19px;font-weight:800;margin-top:8px}
    .go:disabled{background:#8fa59a}
    .ok{background:#e3f6e8;border:2px solid #0a7d32;border-radius:10px;padding:10px;font-weight:700}
    .erro{background:#fde8ea;border:2px solid #c0172b;border-radius:10px;padding:10px;font-weight:700}
    .nota{font-size:14px;color:#5a6570;margin:0}
    .card{background:#fff;border-radius:12px;padding:12px;display:flex;gap:10px;align-items:center;border-left:8px solid #999;box-shadow:0 1px 3px #0002}
    .card.fal{border-left-color:#c25e00}.card.dan{border-left-color:#c0172b}.card.lug{border-left-color:#1c5fb8}
    .tx{flex:1;font-size:16px}.loc{font-size:18px;font-weight:800}
    .ok-btn{min-height:48px;background:#0a7d32;color:#fff;border:0;border-radius:10px;font-weight:800;padding:0 12px}
  `]
})
export class AppComponent implements OnDestroy {
  private api = inject(ApiService);
  tela: Tela = 'login';
  nome = ''; matricula = ''; senha = ''; erro = ''; ok = '';
  codigo = ''; tipo = ''; obs = ''; inicio = 0;
  lista: Ocorrencia[] = [];
  private timer: any;
  tipos = [
    { v: 'faltando', n: 'Faltando', i: '📦', c: 'fal' },
    { v: 'danificado', n: 'Danificado', i: '💥', c: 'dan' },
    { v: 'lugar_errado', n: 'Lugar errado', i: '🔀', c: 'lug' },
  ];

  entrar() {
    this.erro = '';
    this.api.login(this.matricula, this.senha).subscribe({
      next: r => { this.api.token = r.access_token; this.nome = r.nome; this.tela = r.perfil === 'picker' ? 'registro' : 'lista'; if (this.tela === 'lista') this.carregar(); },
      error: () => this.erro = 'Matrícula ou senha incorretas',
    });
  }
  iniciar() { if (!this.inicio) this.inicio = Date.now(); }
  enviar() {
    this.erro = ''; this.ok = '';
    const seg = this.inicio ? Math.round((Date.now() - this.inicio) / 1000) : 0;
    this.api.registrar(this.codigo, this.tipo, this.obs || null, seg).subscribe({
      next: o => { this.ok = `Problema registrado nº ${o.id_ocorrencia}`; this.codigo = ''; this.tipo = ''; this.obs = ''; this.inicio = 0; navigator.vibrate?.(150); },
      error: e => this.erro = e.status === 404 ? 'Local não encontrado. Leia o QR code de novo.' : 'Não foi possível registrar, tente de novo.',
    });
  }
  carregar() {
    this.api.abertas().subscribe(l => this.lista = l);
    clearInterval(this.timer); this.timer = setInterval(() => this.api.abertas().subscribe(l => this.lista = l), 30000);
  }
  resolver(o: Ocorrencia) { this.api.resolver(o.id_ocorrencia).subscribe(() => this.carregar()); }
  sair() { this.api.token = ''; this.nome = ''; this.tela = 'login'; clearInterval(this.timer); }
  nomeTipo(t: string) { return this.tipos.find(x => x.v === t)?.n ?? t; }
  icone(t: string) { return this.tipos.find(x => x.v === t)?.i ?? ''; }
  classe(t: string) { return this.tipos.find(x => x.v === t)?.c ?? ''; }
  ngOnDestroy() { clearInterval(this.timer); }
}
