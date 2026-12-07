import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';

export interface Ocorrencia { id_ocorrencia: number; codigo_local: string; tipo: string; observacao: string | null; status: string; criada_em: string; picker: string; }

@Injectable({ providedIn: 'root' })
export class ApiService {
  private http = inject(HttpClient);
  // em desenvolvimento (ng serve) usa a API local; publicado, usa o mesmo endereço do site
  base = (window as any).PICKREPORT_API ?? (location.hostname === 'localhost' && location.port !== '8000' ? 'http://localhost:8000' : '');
  token = '';

  private h() { return { headers: new HttpHeaders({ Authorization: `Bearer ${this.token}` }) }; }
  login(matricula: string, senha: string) { return this.http.post<any>(`${this.base}/auth/login`, { matricula, senha }); }
  registrar(codigo_local: string, tipo: string, observacao: string | null, tempo_registro_seg: number) {
    return this.http.post<Ocorrencia>(`${this.base}/ocorrencias`, { codigo_local, tipo, observacao, tempo_registro_seg }, this.h());
  }
  abertas() { return this.http.get<Ocorrencia[]>(`${this.base}/ocorrencias`, this.h()); }
  resolver(id: number) { return this.http.patch<Ocorrencia>(`${this.base}/ocorrencias/${id}/resolver`, {}, this.h()); }
}
