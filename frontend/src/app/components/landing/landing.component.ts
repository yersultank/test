import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-landing',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './landing.component.html',
  styleUrl: './landing.component.css',
})
export class LandingComponent {
  constructor(private auth: AuthService) {}
  get loginRoute() { return this.auth.isLoggedIn() ? (this.auth.isAdmin() ? '/admin/dashboard' : '/student/course') : '/login'; }
}
