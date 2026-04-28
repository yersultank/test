import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [FormsModule, CommonModule],
  templateUrl: './login.html',
  styleUrl: './login.css'
})
export class LoginComponent {
  username = '';
  password = '';
  loading = false;
  errorMsg = '';

  constructor(private auth: AuthService, private router: Router) {
    if (auth.isLoggedIn()) {
      this.router.navigate([auth.isAdmin() ? '/admin/dashboard' : '/student/course']);
    }
  }

  onSubmit() {
    if (!this.username.trim() || !this.password.trim()) {
      this.errorMsg = 'Please enter username and password.';
      return;
    }
    this.loading = true;
    this.errorMsg = '';
    this.auth.login({ username: this.username, password: this.password }).subscribe({
      next: res => {
        this.loading = false;
        this.router.navigate([res.user.is_staff ? '/admin/dashboard' : '/student/course']);
      },
      error: err => {
        this.loading = false;
        this.errorMsg = err.status === 401
          ? 'Invalid username or password.'
          : err.status === 0
            ? 'Cannot reach server. Is Django running?'
            : 'Login failed. Please try again.';
      }
    });
  }
}
