import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <header class="topbar">
      <div class="topbar-inner">
        <div class="brand">
          <span class="logo" aria-hidden="true">🛍️</span>
          <div>
            <h1>Platform Store</h1>
            <small>Merch para equipos de plataforma · shop-web</small>
          </div>
        </div>
        <nav aria-label="Tienda">
          <a routerLink="/comprar" routerLinkActive="active">🛒 Comprar</a>
          <a routerLink="/envio" routerLinkActive="active">📦 Seguir mi envío</a>
          <a routerLink="/avisos" routerLinkActive="active">🔔 Mis avisos</a>
        </nav>
      </div>
    </header>
    <main>
      <router-outlet />
    </main>
    <footer>Tienda de la demo «¿Qué se cae si falla X?» · equipo checkout</footer>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AppComponent {}
