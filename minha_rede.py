import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier  # entrada do Random Forest
from sklearn.metrics import accuracy_score
import joblib
# pega o arquivo pkl do oasis, lendo os dados neles
print("1. A carregar os dados...")
df = pd.read_csv('oasis_cross-sectional (1).csv')
# ele tira tabelas que n vao ser usadas, como qual a mao dominante
print("2. A limpar e a tratar os dados...")
df = df.drop(columns=['ID', 'Hand', 'Delay'])

df = df.dropna(subset=['CDR'])

df['SES'] = df['SES'].fillna(df['SES'].median())
df['MMSE'] = df['MMSE'].fillna(df['MMSE'].median())

# Transforma o género M/F em 0 e 1
le = LabelEncoder()
df['M/F'] = le.fit_transform(df['M/F'])

print("3. A organizar as perguntas e respostas...")
y = (df['CDR'] > 0).astype(int)
X = df.drop(columns=['CDR'])

print("4. A separar para treino e teste...")
X_treino, X_teste, y_treino, y_teste = train_test_split(X, y, test_size=0.2, random_state=42)
# ele faz a escola, fazedno um 80/20, fazedno 80 de treinos e 20 de testes, usando o mesmo banco
scaler = StandardScaler()
X_treino = scaler.fit_transform(X_treino)
X_teste = scaler.transform(X_teste)
# usando o modelo de rede neural random forest
print("5. A treinar o modelo Random Forest Inteligente...")
rede_neural = RandomForestClassifier(
    n_estimators=200,      
    max_depth=10,          
    random_state=42        
)
rede_neural.fit(X_treino, y_treino)
# neste parte, pegamos os 20% dos casos que a rede neural não utilizou no treinamento para tirar a prova real
print("6. A testar a inteligência do modelo...")
previsoes = rede_neural.predict(X_teste)
precisao = accuracy_score(y_teste, previsoes)

print(f"\nNova Precisão da IA (Random Forest): {precisao * 100:.2f}%")

# parte importante! ele pega os nossos arquivos modelo_alcheimer.pkl e padronizador.pkl e salva eles, para ele não "apagar" quando fecharmos o VS Code
joblib.dump(rede_neural, 'modelo_alzheimer.pkl')
joblib.dump(scaler, 'padronizador.pkl')
print("Ficheiros guardados com sucesso!")

print("\n--- : GABARITO vs RESPOSTA DA IA (Amostra) ---")
tira_teima = pd.DataFrame({
    'Gabarito (Real)': y_teste[:15].values,
    'Resposta da IA': previsoes[:15]
})
# Neste parte podemos ver como "tira terimosia", basicamente ele não deixa a IA pensar de maneira programada, mas sim força-la a aprender
tira_teima = tira_teima.replace({0: 'Saudável', 1: 'Com Demência'})
print(tira_teima)

print("\n--- Ela esta PENSANDO? ---")
importancias = rede_neural.feature_importances_

tabela_importancia = pd.DataFrame({
    'Característica Médica': X.columns,
    'Importância (%)': importancias * 100
}).sort_values(by='Importância (%)', ascending=False)

print(tabela_importancia)