# belo · Pulso + Mesa — Plata sin fronteras

Aplicación web / PWA de **seguridad pre-firma para pagos instantáneos (`<30 ms`)** y **tesorería compartida multimoneda (`0%` comisión interna + bolsillos productivos `USDT 10% APY`)** diseñada sobre rieles transfronterizos de América Latina.

---

## 1. Módulos de la Solución

- **Belo Pulso — Escudo Pre-Firma (`<30 ms`):**
  - Decodificador determinista **EMVCo Pix CRC16-CCITT (UTF-8)** que audita monto real, moneda ISO (`Tag 53`), llave destino (`CPF/CNPJ`, `$belotag` o URL dinámica `Tag 26`) e integridad criptográfica antes de autorizar el débito.
  - Clasificación en tres niveles de fricción (`VERDE`, `ÁMBAR` con espejo de titularidad y `ROJO` con bóveda de enfriamiento de 15 minutos + co-firma de contacto de confianza).
  - Protección anti-coerción 100% compatible con **LGPD** (booleano local de llamada desconocida activa, cero grabación de audio y cero biometría vocal), detección de dobles cobros sobre preautorizaciones liberadas (`#B`) y bloqueo de *Prompt Injection*.
  - Estado transaccional explícito **`desconocida`** ante *timeouts* de red en caja física para impedir reintentos a ciegas y cargos duplicados.

- **Belo Mesa — Split Multimoneda y Comparador de Corredores (`0%` fee):**
  - Comparador 1-a-1 en tiempo real (`US → CO`, `AR/CO → BR`, `US → VE/PE`, `CO → MX`) contrastando rieles instantáneos (`Cash App ~6s`, `Pix`, `Twin Finance 0%`) frente a los costos promedio de remesas del Banco Mundial (*Remittance Prices Worldwide*).
  - División grupal entre hasta 8 monedas regionales (`BRL`, `COP`, `ARS`, `MXN`, `PEN`, `CLP`, `USD`, `USDT`) usando aritmética financiera `Decimal` exacta (*Largest Remainder*, `$0.00` error de redondeo).
  - Regla automática *Spread-Aware* que enruta excedentes hacia bóvedas productivas **`USDT 10% APY`**.

- **Actividad Regional y Modo Juez Técnico:**
  - Libro auditable con trazabilidad en 7 países y panel técnico deslizable para ejecutar en vivo la suite de 10 evaluaciones (**Golden Dataset `10/10 PASS`**), inspeccionar contratos `TRACE ID` y auditar la tabla inmutable `Outbox` en SQLite WAL.

*(Datos públicos y fuentes verificadas del problema regional en [`docs/validacion_mercado_real.md`](./docs/validacion_mercado_real.md)).*

---

## 2. Arquitectura Técnica

```mermaid
flowchart LR
    subgraph PWA["Frontend PWA (React 18 + TypeScript + Vite + Tailwind)"]
        UI["Interfaz Dual Porcelain / Obsidian<br/>Pulso · Mesa · Actividad Regional"]
        AUDIT["Inspector Técnico Deslizable<br/>10/10 Golden Evals · TRACE ID · Outbox"]
    end

    subgraph API["FastAPI Backend (Arquitectura Hexagonal)"]
        T1["Motor Determinista Tier 1 (<30 ms)<br/>EMVCo CRC16-CCITT · Reglas Fraude · Decimal"]
        AGENTS["Orquestador Contextual In-Process (0 A2A)<br/>Explorer (OpenRouter / Gemini / Fallback) + Shadow -> Judge"]
        LEDGER["Núcleo Transaccional SQLite WAL<br/>creada -> pendiente -> confirmada / fallida / desconocida<br/>idempotency_key + Backoff + Saga + Outbox"]
    end

    UI --> T1
    T1 --> AGENTS
    AGENTS --> LEDGER
    LEDGER --> UI
    LEDGER --> AUDIT
```

### Estructura del Repositorio
- `backend/domain/` — Lógica pura sin I/O (`emvco_parser.py`, `fraud_rules.py`, `fx_treasury.py`, `corridors.py`, `state_machine.py`, `models.py`).
- `backend/adapters/` — Persistencia `SQLite WAL` transaccional con tabla `outbox_events` (`ledger_sqlite.py`, `ledger_schema.py`) y feed sintético multimoneda (`synthetic_feed.py`).
- `backend/agents/` — Orquestación *in-process* con defensa en profundidad donde el Juez determinista impide que un LLM degrade alertas de seguridad o altere montos (`orchestrator.py`, `explorer.py`, `shadow.py`, `judge.py`, `llm_clients.py`, `eval_runner.py`).
- `backend/api/` — Rutas HTTP FastAPI (`routes_pulso.py`, `routes_mesa.py`, `routes_audit.py`).
- `frontend/` — Aplicación React + TypeScript con sistema de diseño dual (`Porcelain Light` / `Obsidian Dark`) y soporte responsivo móvil/escritorio.
- `tests/` — Suite automatizada `pytest` (`23/23` pruebas unitarias, de integración, regresión y seguridad).

---

## 3. Ejecución Local

```powershell
# 1. Crear entorno virtual Python 3.12 e instalar dependencias
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# 2. (Opcional) Configurar OPENROUTER_API_KEY o GEMINI_API_KEY en .env
copy .env.example .env

# 3. Compilar el frontend de producción
cd frontend
npm install
npm run build
cd ..

# 4. Ejecutar la suite completa de pruebas (23 tests)
.\.venv\Scripts\python.exe -m pytest -v

# 5. Iniciar servidor unificado (API + PWA) en http://127.0.0.1:8000
.\start_demo.ps1
```

---

## 4. Despliegue en Nube (Docker / Render / Cloud Run)

El repositorio incluye un [`Dockerfile`](./Dockerfile) multi-etapa (compilación Node 22 + ejecución Python 3.12 no-root `appuser` con `HEALTHCHECK` en `/api/health`) y definición declarativa [`render.yaml`](./render.yaml).

- **Render:** Conectar el repositorio mediante **Blueprint** (`render.yaml`) y definir opcionalmente `OPENROUTER_API_KEY` o `GEMINI_API_KEY` en las variables de entorno.
- **Google Cloud Run:**
  ```bash
  gcloud run deploy belo-pulso-mesa \
    --source . \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars BELO_MODE=synthetic
  ```
