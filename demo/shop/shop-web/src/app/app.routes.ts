import { Routes } from '@angular/router';

/** One lazy route per feature: Comprar, Seguir mi envío and Recibir avisos. */
export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'comprar' },
  { path: 'comprar', loadComponent: () => import('./features/shop/pages/shop.page').then(m => m.ShopPage) },
  { path: 'envio', loadComponent: () => import('./features/tracking/pages/tracking.page').then(m => m.TrackingPage) },
  { path: 'envio/:id', loadComponent: () => import('./features/tracking/pages/tracking.page').then(m => m.TrackingPage) },
  { path: 'avisos', loadComponent: () => import('./features/notices/pages/notices.page').then(m => m.NoticesPage) },
  { path: '**', redirectTo: 'comprar' },
];
