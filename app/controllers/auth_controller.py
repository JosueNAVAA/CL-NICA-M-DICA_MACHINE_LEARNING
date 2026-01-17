"""Controlador para autenticación y manejo de usuarios"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from app.models.usuario import Usuario
from app.extensions import db
from datetime import datetime
import re

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Ruta de login"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        recordar = request.form.get('recordar')
        
        # Validación básica
        if not email or not password:
            flash('Email y contraseña son requeridos', 'error')
            return render_template('login.html')
        
        # Buscar usuario
        usuario = Usuario.query.filter_by(email=email).first()
        
        if usuario and usuario.check_password(password):
            if not usuario.activo:
                flash('Esta cuenta ha sido desactivada', 'error')
                return render_template('login.html')
            
            # Registrar acceso
            usuario.registrar_acceso()
            
            # Login del usuario
            login_user(usuario, remember=bool(recordar))
            
            # Redirigir a página solicitada o dashboard
            next_page = request.args.get('next')
            if next_page and next_page.startswith('/'):
                return redirect(next_page)
            
            flash(f'¡Bienvenido, {usuario.nombre}!', 'success')
            return redirect(url_for('main.dashboard'))
        else:
            flash('Email o contraseña incorrectos', 'error')
    
    return render_template('login.html')


@auth_bp.route('/registro', methods=['GET', 'POST'])
def registro():
    """Ruta de registro de nuevos usuarios"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        password_confirm = request.form.get('password_confirm', '')
        
        # Validaciones
        if not all([nombre, email, password, password_confirm]):
            flash('Todos los campos son requeridos', 'error')
            return render_template('registro.html')
        
        if len(password) < 6:
            flash('La contraseña debe tener al menos 6 caracteres', 'error')
            return render_template('registro.html')
        
        if password != password_confirm:
            flash('Las contraseñas no coinciden', 'error')
            return render_template('registro.html')
        
        if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
            flash('Email inválido', 'error')
            return render_template('registro.html')
        
        # Verificar si usuario existe
        if Usuario.query.filter_by(email=email).first():
            flash('Este email ya está registrado', 'error')
            return render_template('registro.html')
        
        # Crear nuevo usuario
        try:
            nuevo_usuario = Usuario(
                nombre=nombre,
                email=email,
                rol='recepcionista'  # Rol por defecto
            )
            nuevo_usuario.set_password(password)
            
            db.session.add(nuevo_usuario)
            db.session.commit()
            
            flash('Registro exitoso. Por favor inicia sesión', 'success')
            return redirect(url_for('auth.login'))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Error al registrar: {str(e)}', 'error')
    
    return render_template('registro.html')


@auth_bp.route('/logout')
@login_required
def logout():
    """Cierra la sesión del usuario"""
    logout_user()
    flash('Sesión cerrada', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/perfil')
@login_required
def perfil():
    """Perfil del usuario actual"""
    return render_template('perfil.html', usuario=current_user)


@auth_bp.route('/perfil/cambiar-password', methods=['POST'])
@login_required
def cambiar_password():
    """Cambiar contraseña del usuario"""
    password_actual = request.form.get('password_actual', '')
    password_nueva = request.form.get('password_nueva', '')
    password_confirm = request.form.get('password_confirm', '')
    
    if not current_user.check_password(password_actual):
        flash('Contraseña actual incorrecta', 'error')
        return redirect(url_for('auth.perfil'))
    
    if len(password_nueva) < 6:
        flash('La nueva contraseña debe tener al menos 6 caracteres', 'error')
        return redirect(url_for('auth.perfil'))
    
    if password_nueva != password_confirm:
        flash('Las contraseñas no coinciden', 'error')
        return redirect(url_for('auth.perfil'))
    
    current_user.set_password(password_nueva)
    db.session.commit()
    
    flash('Contraseña actualizada exitosamente', 'success')
    return redirect(url_for('auth.perfil'))
