# from selenium import webdriver
from seleniumwire import webdriver
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import *
from webdriver_manager.chrome import ChromeDriverManager
import time
import random
import datetime
import requests
import csv
import string
from fp.fp import FreeProxy
from fake_useragent import UserAgent

# ─────────────────────────────────────────────
#  CONFIGURAÇÕES GERAIS
# ─────────────────────────────────────────────

# Geração automática de dados de usuário
AUTO_GENERATE_USERINFO = True
AUTO_GENERATE_NUMBER   = 5          # Quantas contas criar

# Incluir URL de referência antes de abrir o Instagram (bypass)
INCLUDE_REFER_URL = False

# Tempo de espera padrão para seletores (segundos)
WAIT = 5

# Máximo de tentativas para obter número via SMS-Activate
REQUEST_MAX_TRY = 15

# ─────────────────────────────────────────────
#  SMS-ACTIVATE
# ─────────────────────────────────────────────
API_KEY      = "SEU_API_KEY_AQUI"   # Substitua pela sua chave da sms-activate.org
COUNTRY_CODE = "175"                 # 175 = Austrália. Veja tabela em sms-activate.org

SMS_ACTIVATE_URL = "https://sms-activate.org/stubs/handler_api.php"

phone_request_params = {
    "api_key": API_KEY,
    "action":  "getNumber",
    "country": COUNTRY_CODE,
    "service": "ig",   # "ig" = Instagram na sms-activate
}

status_param = {
    "api_key": API_KEY,
    "action":  "getStatus",
}

# ─────────────────────────────────────────────
#  SELETORES DO INSTAGRAM
# ─────────────────────────────────────────────
SELECTORS = {
    # Página inicial — botão "Criar nova conta"
    "signup_link": [
        "//a[contains(@href,'/accounts/emailsignup/')]",
        "//span[contains(text(),'Criar nova conta')]",
        "//a[contains(text(),'Criar nova conta')]",
        "//a[contains(text(),'Sign up')]",
    ],
    # Campo de e-mail / telefone (primeira tela de cadastro)
    "email_or_phone": [
        "//input[@name='emailOrPhone']",
        "//input[@aria-label='Número de celular, nome de usuário ou email']",
        "//input[@type='text']",
    ],
    # Nome completo
    "full_name": [
        "//input[@name='fullName']",
        "//input[@aria-label='Nome completo']",
    ],
    # Nome de usuário
    "username": [
        "//input[@name='username']",
        "//input[@aria-label='Nome de usuário']",
    ],
    # Senha
    "password": [
        "//input[@name='password']",
        "//input[@aria-label='Senha']",
        "//input[@type='password']",
    ],
    # Botão "Avançar" / "Próximo" / "Cadastrar"
    "next": [
        "//button[@type='submit']",
        "//button[contains(text(),'Avançar')]",
        "//button[contains(text(),'Próximo')]",
        "//button[contains(text(),'Next')]",
        "//button[contains(text(),'Sign up')]",
        "//button[contains(text(),'Cadastrar')]",
    ],
    # Seletor de mês de nascimento
    "birth_month": "//select[@title='Mês:']",
    # Dia de nascimento
    "birth_day":   "//select[@title='Dia:']",
    # Ano de nascimento
    "birth_year":  "//select[@title='Ano:']",
    # Campo de código SMS
    "sms_code": [
        "//input[@name='confirmationCode']",
        "//input[@aria-label='Código de confirmação']",
        "//input[@placeholder='Código de confirmação']",
    ],
    # Aviso de nome de usuário já em uso
    "username_taken": [
        "//*[contains(text(),'Nome de usuário não disponível')]",
        "//*[contains(text(),'Username not available')]",
        "//*[contains(text(),'já está em uso')]",
    ],
    # Botão "Confirmar" no modal de código
    "confirm_code_btn": [
        "//button[contains(text(),'Confirmar')]",
        "//button[contains(text(),'Confirm')]",
        "//button[@type='submit']",
    ],
}

# Sites para visitar antes do Instagram (bypass de bot detection)
SITE_LIST = [
    "https://google.com",
    "https://www.youtube.com",
    "https://www.wikipedia.org",
    "https://www.reddit.com",
]

# ─────────────────────────────────────────────
#  CARREGA PROXIES
# ─────────────────────────────────────────────
proxy_list = []
try:
    with open("./data/Proxy_DB.csv", "r") as f:
        reader = csv.reader(f)
        proxy_list = list(reader)
    print(f"[INFO] {len(proxy_list)} proxies carregados do Proxy_DB.csv")
except Exception as e:
    print(f"[AVISO] Não foi possível carregar Proxy_DB.csv: {e}")


# ─────────────────────────────────────────────
#  FUNÇÕES AUXILIARES
# ─────────────────────────────────────────────

def generate_password(length: int = 12) -> str:
    """Gera uma senha aleatória forte."""
    chars = string.ascii_uppercase + string.ascii_lowercase + string.digits + "!@#$%&*"
    return "".join(random.choice(chars) for _ in range(length))


def generate_username(first: str, last: str) -> str:
    """Gera um nome de usuário único baseado no nome."""
    suffix = random.randint(100, 9999)
    separators = [".", "_", ""]
    sep = random.choice(separators)
    base = f"{first}{sep}{last}".lower()
    # Remove caracteres inválidos para username do Instagram
    base = "".join(c for c in base if c.isalnum() or c in (".", "_"))
    return f"{base}{suffix}"


def get_random_user_agent() -> str:
    try:
        return UserAgent(
            fallback="Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                     "AppleWebKit/537.36 (KHTML, like Gecko) "
                     "Chrome/120.0.0.0 Safari/537.36"
        ).random
    except Exception:
        return (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )


def click_element(driver, selectors: list, wait: int = WAIT) -> bool:
    """Tenta clicar em um elemento usando uma lista de seletores XPath."""
    if isinstance(selectors, str):
        selectors = [selectors]
    for sel in selectors:
        try:
            el = WebDriverWait(driver, wait).until(
                EC.element_to_be_clickable((By.XPATH, sel))
            )
            el.click()
            return True
        except Exception:
            pass
    return False


def find_element(driver, selectors, wait: int = WAIT):
    """Retorna o primeiro elemento encontrado dentre os seletores."""
    if isinstance(selectors, str):
        selectors = [selectors]
    for sel in selectors:
        try:
            return WebDriverWait(driver, wait).until(
                EC.presence_of_element_located((By.XPATH, sel))
            )
        except Exception:
            pass
    return None


def send_keys_to(driver, selectors, text: str, wait: int = WAIT) -> bool:
    """Localiza o campo e digita o texto."""
    el = find_element(driver, selectors, wait)
    if el:
        el.clear()
        time.sleep(0.3)
        el.send_keys(text)
        return True
    return False


def element_exists(driver, selectors, wait: int = 2) -> bool:
    """Verifica se algum dos seletores existe na página."""
    return find_element(driver, selectors, wait) is not None


# ─────────────────────────────────────────────
#  INICIALIZAÇÃO DO DRIVER
# ─────────────────────────────────────────────

def set_driver():
    """Configura e retorna o Chrome WebDriver com proxy e user-agent aleatórios."""
    seleniumwire_options = {}
    seleniumwire_options["exclude_hosts"] = ["google-analytics.com", "doubleclick.net"]

    # Obtém proxy
    proxy_url = None
    try:
        proxy_url = FreeProxy(timeout=1, rand=True).get()
        print(f"[PROXY] FreeProxy: {proxy_url}")
    except Exception:
        if proxy_list:
            raw = random.choice(proxy_list)[0]
            proxy_url = f"http://{raw}"
            print(f"[PROXY] Proxy_DB: {proxy_url}")
        else:
            print("[PROXY] Sem proxy disponível — usando conexão direta.")

    if proxy_url:
        seleniumwire_options["proxy"] = {
            "http":     proxy_url,
            "https":    proxy_url,
            "no_proxy": "localhost,127.0.0.1",
        }

    user_agent = get_random_user_agent()
    print(f"[UA] {user_agent}")

    options = ChromeOptions()
    prefs = {
        "profile.password_manager_enabled": False,
        "credentials_enable_service":       False,
    }
    options.add_experimental_option("prefs", prefs)
    options.add_experimental_option("useAutomationExtension", False)
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--disable-notifications")
    options.add_argument("--ignore-ssl-errors=yes")
    options.add_argument("--ignore-certificate-errors")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument(f"user-agent={user_agent}")
    # options.add_argument("--headless=new")  # Descomente para rodar sem janela

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options,
        seleniumwire_options=seleniumwire_options,
    )

    # Remove propriedade webdriver do navigator para evitar detecção
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"},
    )

    return driver


# ─────────────────────────────────────────────
#  SMS-ACTIVATE: OBTER NÚMERO
# ─────────────────────────────────────────────

def get_phone_number() -> tuple:
    """
    Solicita um número de telefone à sms-activate.org.
    Retorna (activation_id, phone_number) ou ("", "") em caso de falha.
    """
    for attempt in range(REQUEST_MAX_TRY):
        try:
            res = requests.get(url=SMS_ACTIVATE_URL, params=phone_request_params, timeout=10)
            data = res.text
            print(f"[SMS] Tentativa {attempt+1}: {data}")

            if "ACCESS_NUMBER" in data:
                parts = data.split(":")
                activation_id = parts[1]
                number = "+" + parts[2].strip()
                print(f"[SMS] Número obtido: {number} (ID: {activation_id})")
                return activation_id, number

            if "NO_BALANCE" in data:
                print("[SMS] Saldo insuficiente na sms-activate. Encerrando.")
                exit(1)

            if "NO_NUMBERS" in data:
                print("[SMS] Sem números disponíveis para este país/serviço.")

        except Exception as e:
            print(f"[SMS] Erro na requisição: {e}")

        time.sleep(WAIT)

    return "", ""


def get_sms_code(activation_id: str) -> str:
    """
    Aguarda e retorna o código SMS recebido para o activation_id.
    """
    print(f"[SMS] Aguardando código para ID {activation_id}...")
    for attempt in range(REQUEST_MAX_TRY * 2):
        try:
            params = {**status_param, "id": activation_id}
            res = requests.get(url=SMS_ACTIVATE_URL, params=params, timeout=10)
            data = res.text
            print(f"[SMS] Status tentativa {attempt+1}: {data}")

            if "STATUS_OK" in data:
                code = data.split(":")[1].strip()
                print(f"[SMS] Código recebido: {code}")
                return code

            if "STATUS_CANCEL" in data:
                print("[SMS] Ativação cancelada.")
                return ""

        except Exception as e:
            print(f"[SMS] Erro ao verificar status: {e}")

        time.sleep(WAIT * 2)

    return ""


# ─────────────────────────────────────────────
#  CRIAÇÃO DE CONTA INSTAGRAM
# ─────────────────────────────────────────────

def create_instagram_account(
    first_name: str,
    last_name:  str,
    password:   str,
    birthday:   str,   # formato: "MM/DD/YYYY"
    username_manual: str = "",
) -> bool:
    """
    Cria uma conta no Instagram.
    Retorna True em caso de sucesso, False caso contrário.
    """
    driver = None
    try:
        print("\n" + "=" * 60)
        print(f"[CONTA] {first_name} {last_name} | {birthday}")
        print("=" * 60)

        driver = set_driver()

        # Visita site aleatório para parecer humano
        if INCLUDE_REFER_URL:
            ref_url = random.choice(SITE_LIST)
            print(f"[NAV] Visitando referência: {ref_url}")
            driver.get(ref_url)
            time.sleep(random.uniform(2, 4))

        # Abre o Instagram
        print("[NAV] Abrindo instagram.com/accounts/emailsignup/")
        driver.get("https://www.instagram.com/accounts/emailsignup/")
        time.sleep(random.uniform(3, 5))

        # ── PASSO 1: Preenche e-mail/telefone ──────────────────────
        # Usamos o número de telefone obtido via SMS-Activate
        print("[PASSO 1] Obtendo número de telefone...")
        activation_id, phone_number = get_phone_number()
        if not phone_number:
            print("[ERRO] Não foi possível obter número de telefone. Pulando conta.")
            return False

        print(f"[PASSO 1] Preenchendo telefone: {phone_number}")
        if not send_keys_to(driver, SELECTORS["email_or_phone"], phone_number):
            print("[ERRO] Campo de e-mail/telefone não encontrado.")
            return False
        time.sleep(random.uniform(0.5, 1.2))

        # ── PASSO 2: Nome completo ──────────────────────────────────
        full_name = f"{first_name} {last_name}"
        print(f"[PASSO 2] Nome completo: {full_name}")
        if not send_keys_to(driver, SELECTORS["full_name"], full_name):
            print("[ERRO] Campo de nome completo não encontrado.")
            return False
        time.sleep(random.uniform(0.5, 1.0))

        # ── PASSO 3: Senha ──────────────────────────────────────────
        print(f"[PASSO 3] Senha: {password}")
        if not send_keys_to(driver, SELECTORS["password"], password):
            print("[ERRO] Campo de senha não encontrado.")
            return False
        time.sleep(random.uniform(0.5, 1.0))

        # ── PASSO 4: Nome de usuário ────────────────────────────────
        username_try = 0
        username = username_manual if username_manual else generate_username(first_name, last_name)

        while username_try < REQUEST_MAX_TRY:
            print(f"[PASSO 4] Nome de usuário (tentativa {username_try+1}): {username}")
            user_field = find_element(driver, SELECTORS["username"])
            if user_field:
                user_field.clear()
                time.sleep(0.3)
                user_field.send_keys(username)
                time.sleep(random.uniform(1.0, 2.0))

                # Verifica se o username está disponível
                if element_exists(driver, SELECTORS["username_taken"], wait=2):
                    print(f"[AVISO] Username '{username}' indisponível. Gerando novo...")
                    username = generate_username(first_name, last_name)
                    username_try += 1
                    continue
                else:
                    print(f"[OK] Username '{username}' disponível.")
                    break
            else:
                print("[ERRO] Campo de username não encontrado.")
                return False

        if username_try >= REQUEST_MAX_TRY:
            print("[ERRO] Não foi possível encontrar um username disponível.")
            return False

        # ── PASSO 5: Clica em "Avançar" / "Cadastrar" ──────────────
        print("[PASSO 5] Clicando em Avançar/Cadastrar...")
        if not click_element(driver, SELECTORS["next"]):
            print("[ERRO] Botão de avançar não encontrado.")
            return False
        time.sleep(random.uniform(2, 4))

        # ── PASSO 6: Data de nascimento ─────────────────────────────
        print("[PASSO 6] Preenchendo data de nascimento...")
        month, day, year = birthday.split("/")

        month_sel = find_element(driver, SELECTORS["birth_month"])
        if month_sel:
            Select(month_sel).select_by_value(month)
            time.sleep(0.5)

        day_sel = find_element(driver, SELECTORS["birth_day"])
        if day_sel:
            Select(day_sel).select_by_value(day)
            time.sleep(0.5)

        year_sel = find_element(driver, SELECTORS["birth_year"])
        if year_sel:
            Select(year_sel).select_by_value(year)
            time.sleep(0.5)

        # Clica em Avançar
        print("[PASSO 6] Clicando em Avançar (data de nascimento)...")
        click_element(driver, SELECTORS["next"])
        time.sleep(random.uniform(2, 4))

        # ── PASSO 7: Código de confirmação SMS ──────────────────────
        print("[PASSO 7] Aguardando campo de código SMS...")
        code_field = find_element(driver, SELECTORS["sms_code"], wait=WAIT * 2)
        if code_field:
            sms_code = get_sms_code(activation_id)
            if not sms_code:
                print("[ERRO] Código SMS não recebido.")
                return False

            print(f"[PASSO 7] Inserindo código SMS: {sms_code}")
            code_field.clear()
            code_field.send_keys(sms_code)
            time.sleep(random.uniform(1, 2))

            # Confirma o código
            click_element(driver, SELECTORS["confirm_code_btn"])
            time.sleep(random.uniform(3, 5))
        else:
            print("[AVISO] Campo de código SMS não apareceu — pode ter pulado esta etapa.")

        # ── PASSO 8: Finalização ────────────────────────────────────
        # Tenta clicar em qualquer botão de confirmação restante
        click_element(driver, SELECTORS["next"], wait=3)
        time.sleep(random.uniform(3, 5))

        # ── SALVA OS DADOS ──────────────────────────────────────────
        print("[SALVAR] Salvando conta em instagram_created.txt...")
        with open("instagram_created.txt", "a", encoding="utf-8") as f:
            f.write(
                f"{username}\t{password}\t{phone_number}\t{birthday}\t"
                f"{first_name} {last_name}\n"
            )

        print(f"[SUCESSO] Conta criada: @{username}")
        driver.quit()
        return True

    except Exception as e:
        print(f"[EXCEÇÃO] {e}")
        if driver:
            try:
                driver.quit()
            except Exception:
                pass
        return False


# ─────────────────────────────────────────────
#  FUNÇÃO PRINCIPAL
# ─────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  AUTO CRIADOR DE CONTAS INSTAGRAM")
    print("=" * 60)

    user_number = 0
    first_names = []
    last_names  = []
    user_infos  = []

    if AUTO_GENERATE_USERINFO:
        user_number = AUTO_GENERATE_NUMBER

        print("[INIT] Carregando First_Name_DB.csv...")
        try:
            with open("./data/First_Name_DB.csv", "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                first_names = [row[0] for row in reader if row]
        except Exception as e:
            print(f"[ERRO] First_Name_DB.csv: {e}")
            quit()

        print("[INIT] Carregando Last_Name_DB.csv...")
        try:
            with open("./data/Last_Name_DB.csv", "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                last_names = [row[0] for row in reader if row]
        except Exception as e:
            print(f"[ERRO] Last_Name_DB.csv: {e}")
            quit()

        print(f"[INIT] {len(first_names)} primeiros nomes | {len(last_names)} sobrenomes")
    else:
        print("[INIT] Carregando user.csv...")
        try:
            with open("user.csv", "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                user_infos = list(reader)
            user_number = len(user_infos)
        except Exception as e:
            print(f"[ERRO] user.csv: {e}")
            quit()

    success_count = 0
    fail_count    = 0

    for i in range(user_number):
        print(f"\n[LOOP] Conta {i+1} de {user_number}")

        if AUTO_GENERATE_USERINFO:
            first_name = random.choice(first_names)
            last_name  = random.choice(last_names)
            password   = generate_password()
            month      = str(random.randint(1, 12))
            day        = str(random.randint(1, 28))
            year       = str(random.randint(1990, 2000))
            birthday   = f"{month}/{day}/{year}"
            username_manual = ""
        else:
            row = user_infos[i]
            if not row or row[0].lower() == "firstname":
                continue
            first_name      = row[0]
            last_name       = row[1]
            password        = row[2]
            birthday        = row[3]
            username_manual = row[4] if len(row) > 4 else ""

        result = create_instagram_account(
            first_name=first_name,
            last_name=last_name,
            password=password,
            birthday=birthday,
            username_manual=username_manual,
        )

        if result:
            success_count += 1
        else:
            fail_count += 1

        # Pausa aleatória entre contas para evitar bloqueio
        if i < user_number - 1:
            pause = random.uniform(10, 25)
            print(f"[PAUSA] Aguardando {pause:.1f}s antes da próxima conta...")
            time.sleep(pause)

    print("\n" + "=" * 60)
    print(f"  RESULTADO FINAL")
    print(f"  Sucesso : {success_count}")
    print(f"  Falha   : {fail_count}")
    print(f"  Total   : {user_number}")
    print("=" * 60)
    print("  Contas salvas em: instagram_created.txt")
    print("=" * 60)


if __name__ == "__main__":
    main()
