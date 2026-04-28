import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

export const adminGuard = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.isAdmin()) return true;
  return router.createUrlTree([auth.isLoggedIn() ? '/student/course' : '/login']);
};

export const studentGuard = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.isStudent()) return true;
  return router.createUrlTree([auth.isLoggedIn() ? '/admin/dashboard' : '/login']);
};

export const authGuard = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.isLoggedIn()) return true;
  return router.createUrlTree(['/login']);
};
