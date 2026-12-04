import { ChangeDetectionStrategy, Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  template: `
    <main>
      <header>
        <h1>shop-web</h1>
        <nav aria-label="Tienda">
          <a routerLink="/comprar" routerLinkActive="active">Comprar</a>
          <a routerLink="/envio" routerLinkActive="active">Seguir mi envío</a>
          <a routerLink="/avisos" routerLinkActive="active">Mis avisos</a>
        </nav>
      </header>
      <router-outlet />
    </main>
  `,
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AppComponent {}
