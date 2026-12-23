# Despliegue paso a paso

Cómo poner en marcha la API en AWS, el agente en ElevenLabs, el despliegue desde GitHub Actions, la evaluación y el chat de texto. Todo con planes gratuitos. Los planes cambian, así que antes de cada paso conviene mirar la página oficial: lo de aquí se comprobó el 12 de diciembre de 2026.

## Antes de empezar

Cinco reglas para que siga siendo gratis:

1. En AWS, elige el plan gratuito y no lo cambies al de pago.
2. En ElevenLabs, no compres créditos ni actives el pago por uso.
3. No contrates un número de teléfono: las llamadas se hacen desde el navegador.
4. Lanza a mano las pruebas que gastan cuota (las del agente y las del juez), no en cada cambio.
5. Las claves no van nunca al repositorio ni a un chat. Van en tu `.env` local y en los secretos de GitHub.

Genera la cabecera secreta que compartirán la API y el agente, y guárdala en tu gestor de contraseñas y en `.env` (copia `.env.example`):

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 1. La API en AWS

**Cuenta.** Regístrate con el plan gratuito. Con ese plan AWS no cobra: cuando se acaban los créditos o los seis meses, la cuenta se para. No pulses «Plan de actualización». Si el registro te pide una tarjeta, es para verificar la cuenta.

**Región.** Desde octubre de 2026, el registro de AWS para cuentas nuevas trabaja en una sola región, que depende del país de tu dirección: con una dirección de España, Estocolmo (`eu-north-1`). El proyecto está preparado para ella: allí están Titan Text Embeddings V2 y Nova Lite, que es el juez, sin salir de la región. Estas cuentas no pueden repartir llamadas entre regiones, así que el juez no usa un perfil de inferencia. Si tu cuenta está en otra región, comprueba en la tabla de disponibilidad de Bedrock que tiene los dos modelos.

**Créditos.** La página de inicio de la consola enseña actividades que dan créditos. Varias tienen que ver con este proyecto: usar un modelo en la zona de pruebas de Bedrock (prueba ahí Nova Lite), crear una aplicación web con Lambda y crear una tabla de DynamoDB.

**Despliegue.** Abre AWS CloudShell, la terminal de la consola (abajo a la izquierda). Se abre en la región de tu cuenta y ya trae Python, SAM y tus credenciales:

```bash
git clone https://github.com/AngelorumCSE/agente-voz-soporte.git
cd agente-voz-soporte
read -rs CABECERA_SECRETA && export CABECERA_SECRETA && echo "Cabecera guardada: ${#CABECERA_SECRETA} caracteres"
```

Cuando se quede esperando, pega la cabecera una sola vez y pulsa Intro. No se ve al pegarla; al terminar tiene que salir «Cabecera guardada: 43 caracteres». Después:

```bash
set -o pipefail
python3 backend/construir_indice.py                   # embeddings de Titan para los 103 fragmentos
sam deploy --template-file infra/template.yaml --stack-name agente-voz-soporte \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides CabeceraSecreta="$CABECERA_SECRETA" 2>&1 | sed "s/$CABECERA_SECRETA/****/g"
URL_API=$(aws cloudformation describe-stacks --stack-name agente-voz-soporte \
  --query "Stacks[0].Outputs[?OutputKey=='UrlApi'].OutputValue" --output text)
echo "$URL_API"
```

`sam deploy` enseña en pantalla los parámetros con los que despliega, la cabecera incluida: el `sed` la tapa con asteriscos. El código solo usa boto3, que ya viene en el entorno de Lambda, así que `sam deploy` lo empaqueta tal cual y no hace falta `sam build`. Apunta la URL en `URL_API` de tu `.env`.

**Comprobación.** Las tres respuestas tienen que ser «ok», unos fragmentos de «Tarifas de fibra» y un 401:

```bash
curl -s "${URL_API}salud"
curl -s "${URL_API}buscar" -H "X-Clave-Agente: $CABECERA_SECRETA" \
  -d '{"pregunta": "¿Cuánto cuesta la fibra de 600 megas?"}'
curl -s -o /dev/null -w "%{http_code}\n" "${URL_API}buscar" -d '{"pregunta": "hola"}'
```

**Medir la búsqueda.** Desde tu ordenador, con `.env` relleno:

```bash
python -m evaluacion.medir_busqueda --modo api
python -m evaluacion.informe --readme
```

## 2. El agente en ElevenLabs

1. Crea una cuenta gratuita, sin método de pago.
2. Crea una clave de la API en la configuración de la cuenta (MCP and API > API keys). Deja «Restrict Key» activado, con «ElevenAgents» en Write, «Voices» en Read y todo lo demás en No Access, y ponla en `ELEVENLABS_API_KEY` de tu `.env`.
3. Instala la CLI: `npm install -g @elevenlabs/cli`.
4. Sube el secreto, las dos herramientas y el agente:

   ```bash
   python -m agente.preparar --prompt v1 --publicar
   ```

   El guion guarda la cabecera como secreto de ElevenLabs, apunta las herramientas a tu `URL_API` y escribe los identificadores en `agente/*.json`. Haz commit de esos cambios: así la configuración del agente queda versionada.

5. En el panel de ElevenLabs, abre «Asistente de Tervalia». El selector del LLM enseña el coste estimado de cada modelo: el elegido, `gemini-3.5-flash-lite`, es de los baratos. Si cambias la voz o el modelo en el panel, tráete el cambio al repositorio con `cd agente && elevenlabs agents pull --update --sparse`.
6. Prueba primero por texto y cierra cada prueba al acabar (New conversation): una conversación abierta sigue contando hasta que la corta el límite de 5 minutos. Después haz dos o tres llamadas de voz y apunta lo que falle: cifras mal dichas, interrupciones, silencios largos, palabras que no entiende.
7. Comprueba que la incidencia de una de esas llamadas aparece en la tabla `agente-voz-soporte-incidencias` de DynamoDB.

El agente tiene activada la autenticación por URL firmada, para que nadie gaste tus minutos con el enlace público (su identificador queda en este repositorio). Si el panel no te deja hablar con él, desactívala en la pestaña de seguridad del agente mientras pruebas.

## 3. Despliegue desde GitHub Actions

**Rol con OIDC.** En CloudShell:

```bash
aws cloudformation deploy --template-file infra/rol-github.yaml \
  --stack-name agente-voz-soporte-github --capabilities CAPABILITY_IAM
aws cloudformation describe-stacks --stack-name agente-voz-soporte-github \
  --query "Stacks[0].Outputs" --output table
```

La plantilla ya trae el «sub» del token de GitHub de este repositorio, con sus identificadores numéricos. Si la cuenta ya tenía el proveedor OIDC de GitHub, añade `--parameter-overrides CrearProveedorOidc=no`.

**Variables y secretos.** Desde tu ordenador, con los valores que ha sacado el último comando:

```bash
gh variable set AWS_REGION --body eu-north-1
gh variable set AWS_ROL_GITHUB --body "<RolGithub>"
gh variable set AWS_ROL_CLOUDFORMATION --body "<RolCloudFormation>"
gh variable set AWS_CUBETA_ARTEFACTOS --body "<CubetaArtefactos>"
gh secret set CABECERA_SECRETA      # te pide el valor sin enseñarlo
gh secret set ELEVENLABS_API_KEY
```

Desde ese momento, cada cambio en `main` que toque `backend/`, `docs_empresa/` o la plantilla pasa las pruebas, reconstruye el índice y despliega. Mientras no existan las variables, los flujos de despliegue y de evaluación se saltan en lugar de fallar.

## 4. Evaluación

1. Genera las pruebas a partir de los escenarios y súbelas:

   ```bash
   python -m evaluacion.crear_pruebas
   cd agente && elevenlabs tests push && cd ..
   ```

   Haz commit de `agente/tests.json` y `agente/test_configs/`.

2. En GitHub, en Actions > Evaluación > Run workflow, lanza el prompt `v1` con «todo». El flujo ejecuta las pruebas de ElevenLabs y el juez, y guarda los resultados en `evaluacion/resultados/v1/`.

   Si no has montado el despliegue desde GitHub (paso 3), lánzalo a mano: las pruebas desde tu ordenador, con `python -m evaluacion.lanzar_pruebas --prompt v1`, y el juez en CloudShell, que ya tiene credenciales de AWS, con `python -m evaluacion.juez --prompt v1`.

   Ojo con la cuota: cada simulación gasta unos 600 créditos de ElevenLabs y cada prueba de herramienta o de respuesta, unos 40. Las 29 juntas pasan de los 10.000 que da el plan gratuito al mes. Con ese plan, lanza las simulaciones por partes con `--escenario` y `--tipo`. Si alguna se queda sin cuota, sale como «sin_creditos» y no cuenta como fallo. Si cambias cómo se leen los resultados, `python -m evaluacion.lanzar_pruebas --prompt v1 --rehacer` los vuelve a escribir sin lanzar nada.

3. Trae los resultados (`git pull`) y etiqueta a mano las conversaciones sin mirar lo que dijo el juez:

   ```bash
   python -m evaluacion.etiquetar --prompt v1 --cuantas 30
   python -m evaluacion.acuerdo --prompt v1
   ```

   Si el acuerdo es bajo, corrige `evaluacion/rubrica_juez.md` y vuelve a pasar el juez (Run workflow con «juez») antes de fiarte de sus notas.

4. Mira los fallos, escribe `agente/prompts/v2.md` y apunta en `agente/CAMBIOS.md` qué cambiaste y por qué. Lanza la evaluación con `v2`, etiqueta también algunas conversaciones de la versión 2 y actualiza las cifras:

   ```bash
   python -m evaluacion.acuerdo --prompt v1 --prompt v2
   python -m evaluacion.informe --readme
   ```

5. Publica la versión que gane: `python -m agente.preparar --prompt v2 --publicar`.

## 5. Grabación

Graba la pantalla con sonido mientras haces una llamada de 60 a 90 segundos desde el panel, en la que el agente resuelve una duda y abre una incidencia. Guárdala como `demo/llamada.mp4` y enlázala en el README, en «Una conversación».

## 6. El chat de texto

1. En Cloudflare, crea una cuenta gratuita y no añadas ningún método de pago. En **Workers AI > Use REST API** está el identificador de la cuenta, y el botón para crear una clave que solo sirve para Workers AI. Ponlos en `.env` como `CLOUDFLARE_CUENTA` y `CLOUDFLARE_CLAVE`.
2. Si has cambiado la documentación, repite `python chat/indexar.py` y sube `chat/indice.json`.
3. En Vercel, importa el repositorio y elige `chat` como **Root Directory**. Añade las dos variables de antes en **Environment Variables**. A partir de ahí, cada cambio en `chat/` que llegue a `main` se publica solo.

Para medir la búsqueda del chat: `python -m evaluacion.medir_busqueda --modo chat`.

## Si algo no sale

| Problema | Qué hacer |
|---|---|
| Bedrock no deja usar Titan o Nova en tu cuenta | Mira el mensaje de error en la página de Bedrock de la consola. Mientras se resuelve, despliega con `ModoBusqueda=palabras` (el índice, con `--sin-embeddings`) y deja el juez para más adelante: las pruebas de ElevenLabs ya traen su propio evaluador. |
| No puedes crear el rol de GitHub con OIDC | Despliega siempre desde CloudShell y lanza allí la evaluación: `pip3 install --user -r requirements.txt`, la clave con `read -rs ELEVENLABS_API_KEY && export ELEVENLABS_API_KEY` y después `lanzar_pruebas` y `juez`. GitHub Actions se queda con las pruebas de PyTest, que no necesitan la nube. |
| GitHub no puede asumir el rol | Comprueba el «sub» con `gh api repos/AngelorumCSE/agente-voz-soporte/actions/oidc/customization/sub` y que coincide con el parámetro `SujetoGithub`. |
| Se acaba la cuota de ElevenLabs | Espera al mes siguiente y mientras tanto avanza con el README, el juez y las etiquetas. |
| Se acaban los seis meses o los créditos de AWS | La API se apaga. El proyecto sigue valiendo si la grabación y los resultados están en el repositorio. |
| Se escapa una clave en un commit | Anúlala en el servicio y crea otra. Borrar el commit no basta. |
