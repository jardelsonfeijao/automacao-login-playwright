from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from playwright.async_api import async_playwright
import asyncio

app = FastAPI()

class LoginRequest(BaseModel):
    url: str
    username: str
    password: str

@app.post("/api/login")
async def login_endpoint(request: LoginRequest):
    try:
        result = await perform_login(request.url, request.username, request.password)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def perform_login(url: str, username: str, password: str):
    print("=== Iniciando automação de login ===")

    async with async_playwright() as p:
        print("[1] Iniciando navegador Chromium...")

        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--ignore-certificate-errors",
                "--disable-blink-features=AutomationControlled"
            ]
        )

        context = await browser.new_context(ignore_https_errors=True)
        page = await context.new_page()

        try:
            print(f"[2] Indo para URL: {url}")
            await page.goto(url, wait_until="commit", timeout=180000)
            print(f"[3] Página carregada com sucesso. URL atual: {page.url}")

            # Aguarda o campo CPF aparecer
            print("[4] Aguardando campo de CPF (id='accountId')...")
            await page.wait_for_selector("input#accountId", timeout=30000)
            print("[5] Campo CPF encontrado. Preenchendo...")

            await page.fill("input#accountId", username)
            print("[6] CPF preenchido.")

            # Clica no botão "Continuar"
            print("[7] Clicando em botão para prosseguir para senha...")
            await page.click("button#enter-account-id")
            print("[8] Botão de continuar clicado.")

            # Aguarda um pouco para processamento
            await asyncio.sleep(3)

            # AGUARDA A DIV #login-password APARECER
            print("[9] Aguardando div #login-password aparecer...")
            await page.wait_for_selector("#login-password", state="visible", timeout=30000)
            print("[10] Div de senha encontrada e visível!")

            # Agora sim, preenche a senha
            print("[11] Preenchendo campo de senha...")
            await page.fill("input#password", password)
            print("[12] Senha preenchida.")

            # Clica no botão de login
            print("[13] Clicando no botão de login...")
            await page.click("button#submit-button")
            print("[14] Login submetido. Aguardando redirecionamento...")

            await page.wait_for_load_state("commit", timeout=120000)
            current_url = page.url
            print(f"[15] Página após login: {current_url}")

            success = (
                "login" not in current_url.lower() and
                "error" not in current_url.lower()
            )

            return {
                "success": success,
                "current_url": current_url,
                "message": "Login realizado com sucesso" if success else "Possível falha no login"
            }

        except Exception as e:
            print(f"Erro durante o login: {e}")
            await page.screenshot(path="erro_final.png")
            raise

        finally:
            await browser.close()