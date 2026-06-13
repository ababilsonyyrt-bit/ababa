from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import numpy as np
import joblib
import mysql.connector
from mysql.connector import Error
import hashlib
from datetime import datetime
from functools import wraps
import os

app = Flask(__name__)
app.secret_key = 'sua_chave_secreta_super_segura_aqui'
CORS(app)

# ============= CONFIGURAÇÃO DO BANCO DE DADOS =============
def conectar_banco():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="usuarios"
        )
    except Error as e:
        print(f"Erro na conexão: {e}")
        return None

# ============= CARREGAMENTO DO MODELO DE IA =============
try:
    modelo = joblib.load('modelo_alzheimer.pkl')
    scaler = joblib.load('padronizador.pkl')
    print("✓ Modelos carregados com sucesso!")
except Exception as e:
    print(f"✗ Erro ao carregar modelos: {e}")
    modelo = None
    scaler = None

# ============= FUNÇÕES AUXILIARES =============
def criptografar_senha(senha):
    return hashlib.sha256(senha.encode()).hexdigest()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

# ============= ROTAS - PÁGINAS HTML =============

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/teste_rapido')
def teste_rapido():
    return render_template('teste_rapido.html')

@app.route('/teste')
@login_required
def teste():
    return render_template('teste.html')

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/sobre')
def sobre():
    return render_template('sobre.html')

# ============= APIs DE AUTENTICAÇÃO =============

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'sucesso': False, 'mensagem': 'Usuário e senha são obrigatórios'}), 400
    
    conexao = conectar_banco()
    if not conexao:
        return jsonify({'sucesso': False, 'mensagem': 'Erro ao conectar ao banco'}), 500
    
    try:
        cursor = conexao.cursor()
        senha_cripto = criptografar_senha(password)
        sql = "SELECT id FROM usuarios WHERE username = %s AND password = %s"
        cursor.execute(sql, (username, senha_cripto))
        resultado = cursor.fetchone()
        
        if resultado:
            session['user_id'] = resultado[0]
            session['username'] = username
            return jsonify({'sucesso': True, 'mensagem': 'Login realizado com sucesso!'})
        else:
            return jsonify({'sucesso': False, 'mensagem': 'Usuário ou senha incorretos'}), 401
    except Error as e:
        return jsonify({'sucesso': False, 'mensagem': f'Erro: {e}'}), 500
    finally:
        cursor.close()
        conexao.close()

@app.route('/api/cadastro', methods=['POST'])
def api_cadastro():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'sucesso': False, 'mensagem': 'Preencha todos os campos'}), 400
    
    conexao = conectar_banco()
    if not conexao:
        return jsonify({'sucesso': False, 'mensagem': 'Erro ao conectar ao banco'}), 500
    
    try:
        cursor = conexao.cursor()
        senha_cripto = criptografar_senha(password)
        sql = "INSERT INTO usuarios (username, password) VALUES (%s, %s)"
        cursor.execute(sql, (username, senha_cripto))
        conexao.commit()
        return jsonify({'sucesso': True, 'mensagem': 'Usuário cadastrado com sucesso!'})
    except Error as e:
        if 'Duplicate' in str(e):
            return jsonify({'sucesso': False, 'mensagem': 'Usuário já existe'}), 400
        return jsonify({'sucesso': False, 'mensagem': f'Erro: {e}'}), 500
    finally:
        cursor.close()
        conexao.close()

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'sucesso': True, 'mensagem': 'Sessão encerrada'})

# ============= APIs DE PREDIÇÃO =============

@app.route('/api/prever', methods=['POST'])
def api_prever():
    """API para fazer predição com o modelo de IA"""
    if modelo is None or scaler is None:
        return jsonify({'sucesso': False, 'mensagem': 'Modelo não carregado'}), 500
    
    data = request.json
    
    try:
        # Extrai os dados do paciente
        genero = 0 if data.get('genero') == 'Masculino' else 1
        idade = float(data.get('idade'))
        educacao = float(data.get('educacao'))
        ses = float(data.get('ses'))
        mmse = float(data.get('mmse'))
        etiv = float(data.get('etiv'))
        nwbv = float(data.get('nwbv'))
        asf = float(data.get('asf'))
        
        # Cria vetor para predição
        vetor_paciente = np.array([[genero, idade, educacao, ses, mmse, etiv, nwbv, asf]])
        
        # Padroniza e faz predição
        dados_escala = scaler.transform(vetor_paciente)
        previsao = modelo.predict(dados_escala)
        probabilidade = modelo.predict_proba(dados_escala)
        confianca = np.max(probabilidade) * 100
        
        resultado = "COM DEMÊNCIA" if previsao[0] == 1 else "SAUDÁVEL"
        
        return jsonify({
            'sucesso': True,
            'resultado': resultado,
            'confianca': round(confianca, 2),
            'mmse': mmse
        })
    except Exception as e:
        return jsonify({'sucesso': False, 'mensagem': f'Erro na predição: {e}'}), 400

@app.route('/api/data_info', methods=['GET'])
def api_data_info():
    """Retorna informações de data/hora para o teste rápido"""
    agora = datetime.now()
    
    meses = {
        1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
        5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
        9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
    }
    
    dias_semana = {
        0: "Segunda-Feira", 1: "Terça-Feira", 2: "Quarta-Feira",
        3: "Quinta-Feira", 4: "Sexta-Feira", 5: "Sábado", 6: "Domingo"
    }
    
    return jsonify({
        'ano': agora.year,
        'mes': meses[agora.month],
        'dia_semana': dias_semana[agora.weekday()]
    })

@app.route('/api/usuario_info', methods=['GET'])
def api_usuario_info():
    """Retorna informações do usuário logado"""
    if 'user_id' in session:
        return jsonify({
            'logado': True,
            'username': session.get('username')
        })
    return jsonify({'logado': False})

# ============= SERVIR IMAGENS =============

@app.route('/imgs/<filename>')
def serve_imgs(filename):
    """Serve imagens da pasta imgs"""
    from flask import send_from_directory
    return send_from_directory('imgs', filename)

# ============= TRATAMENTO DE ERROS =============

@app.errorhandler(404)
def nao_encontrado(error):
    return jsonify({'erro': 'Página não encontrada'}), 404

@app.errorhandler(500)
def erro_servidor(error):
    return jsonify({'erro': 'Erro interno do servidor'}), 500

# ============= INICIAR SERVIDOR =============

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=5000)
