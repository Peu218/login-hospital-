# Instalação e execução no Windows (Visual Studio Code)

## 1. Pré-requisito
Python 3.10 ou superior (<https://www.python.org/downloads/>). Na instalação, marque **Add python.exe to PATH**. Confira em um terminal:
```powershell
python --version
```

## 2. Abrir a pasta no VS Code
1. Abra o VS Code.
2. **Arquivo > Abrir Pasta…** e escolha a pasta `LivroAzul`.
3. **Terminal > Novo Terminal** (abre já dentro da pasta).

## 3. Criar o ambiente virtual
```powershell
python -m venv .venv
```

## 4. Ativar o ambiente virtual
PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```
Se aparecer erro de "execução de scripts desabilitada", rode uma vez nesta janela e repita o comando:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```
No Prompt de Comando (cmd): `.venv\Scripts\activate.bat`. O terminal passa a mostrar `(.venv)` no início da linha. No VS Code, escolha o interpretador `.venv` em **Ctrl+Shift+P > Python: Select Interpreter**.

## 5. Instalar as dependências
```powershell
pip install -r requirements.txt
```
O arquivo fixa o Flet na versão 0.28.3, para a qual o código foi escrito. Confira com `pip show flet`.

## 6. Executar os testes
```powershell
python -m unittest discover -s tests -t . -v
```
Resultado esperado: todos os testes com `ok` e a linha final `OK`.

## 7. Iniciar o aplicativo
```powershell
python src\main.py
```
O navegador abre em `http://localhost:8550`. Se não abrir, acesse o endereço manualmente. Para usar outra porta: `$env:LIVRO_AZUL_PORT=8600` antes do comando.

## 8. Encerrar corretamente
Clique no terminal e pressione `Ctrl+C`; depois feche a aba do navegador. Ao fechar a aba, o tempo pendente da sessão é gravado.

## 9. Se você já usava a versão anterior
Copie o `users.json` antigo para a pasta `data\`. Na primeira execução as contas são importadas e o arquivo é renomeado para `users.json.migrated`. Os logins antigos continuam funcionando.

## Problemas comuns
- `ModuleNotFoundError: flet`: o ambiente virtual não está ativo ou o passo 5 não foi feito.
- Erro sobre `ft.Colors`, `ft.Icons` ou `ft.app`: versão do Flet diferente da 0.28.3. Rode `pip install "flet[all]==0.28.3"`.
- Porta ocupada: use outra porta (passo 7).
