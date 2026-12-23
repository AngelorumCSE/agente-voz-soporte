# Montarlo desde cero

Hacen falta cuentas gratuitas de AWS, ElevenLabs, Cloudflare y Vercel. En ninguna hay que activar un plan de pago. El chat y el agente de voz son independientes: se puede montar solo uno.

Antes de empezar, copia `.env.example` como `.env` y ve rellenándolo. Ese archivo no se sube al repositorio.

## El chat

1. En Cloudflare, entra en **Workers AI > Use REST API**. Ahí están el identificador de la cuenta y el botón para crear una clave que solo sirve para Workers AI. Van en `CLOUDFLARE_CUENTA` y `CLOUDFLARE_CLAVE`.
2. En Vercel, importa el repositorio, elige `chat` como **Root Directory** y añade esas dos variables en **Environment Variables**.

A partir de ahí, cada cambio en `chat/` que llegue a `main` se publica solo. Si cambia la documentación, hay que repetir `python chat/indexar.py` y subir el nuevo `chat/indice.json`.

## El agente de voz

### 1. La API en AWS

La clave que comparten la API y el agente es un texto largo cualquiera. Este comando crea una. Guárdala en `CABECERA_SECRETA`:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Después abre CloudShell, la terminal que hay dentro de la consola de AWS. Ya trae Python, SAM y tus credenciales.

```bash
git clone https://github.com/AngelorumCSE/agente-voz-soporte.git
cd agente-voz-soporte
python3 backend/construir_indice.py       # calcula los embeddings de la documentación

read -rs CABECERA                         # pega aquí la clave y pulsa Intro: no se ve al pegarla
sam deploy --template-file infra/template.yaml --stack-name agente-voz-soporte \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides "CabeceraSecreta=$CABECERA" | sed "s/$CABECERA/****/g"
```

`sam deploy` enseña en pantalla los valores que usa, y el `sed` del final tapa la clave. Cuando termina, escribe la dirección de la API en `UrlApi`. Va en `URL_API`.

Para comprobar que funciona:

```bash
curl "${URL_API}salud"
curl "${URL_API}buscar" -H "X-Clave-Agente: $CABECERA" \
  -d '{"pregunta": "¿Cuánto cuesta la fibra de 600 megas?"}'
```

La plantilla da permiso para actualizar la API a mi repositorio de GitHub. Si lo montas en otro, cambia el «sub» de `RolGithub`. El que te toca sale con `gh api repos/USUARIO/REPOSITORIO/actions/oidc/customization/sub`.

### 2. El agente en ElevenLabs

1. Crea una clave de la API y ponla en `ELEVENLABS_API_KEY`.
2. En los secretos del espacio de trabajo, crea uno con el valor de `CABECERA_SECRETA`.
3. Pon la dirección de tu API y el identificador de ese secreto en los dos archivos de `agente/tool_configs/`.
4. Instala la herramienta de ElevenLabs y publica el agente:

   ```bash
   npm install -g @elevenlabs/cli
   python -m agente.publicar v1
   ```

### 3. Que GitHub actualice la API solo

Hoy la API se actualiza a mano, repitiendo el paso 1. El flujo de [`despliegue.yml`](../.github/workflows/despliegue.yml) lo hace en cada cambio de `backend/` o de la documentación, sin guardar ninguna clave de AWS en GitHub. Para activarlo solo falta decirle qué rol tiene que usar, que es la salida `RolGithub` del despliegue:

```bash
gh variable set AWS_ROL_GITHUB --body "arn:aws:iam::..."
```

### 4. Las pruebas del agente

```bash
python -m evaluacion.crear_pruebas                      # de escenarios.yaml a pruebas de ElevenLabs
cd agente && elevenlabs tests push && cd ..             # las sube
python -m evaluacion.lanzar_pruebas v1 E01_simulacion   # lanza una
python -m evaluacion.juez v1                            # el juez, con credenciales de AWS
```

Una simulación gasta unos 600 créditos y las otras pruebas, unos 40. Las 29 juntas pasan de los 10.000 que ElevenLabs da gratis al mes, así que hay que repartirlas.
