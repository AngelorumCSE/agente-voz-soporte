# Despliegue paso a paso

Cómo poner en marcha la API en AWS, el agente en ElevenLabs, el despliegue desde GitHub Actions y la evaluación. Todo con planes gratuitos. Los planes cambian, así que antes de cada paso conviene mirar la página oficial: lo de aquí se comprobó el 12 de diciembre de 2026.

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

**Cuenta.** Regístrate con el plan gratuito. Si el registro te pide un método de pago, es para verificar tu identidad: el plan gratuito no cobra mientras no lo cambies.

**Región.** Usa Europa (Fráncfort), `eu-central-1`, y no la cambies después. Allí está Titan Text Embeddings V2 y, a través del perfil de inferencia de la UE, Nova 2 Lite, que es el juez. Los modelos de Anthropic no hacen falta.

**Créditos.** La consola de facturación enseña las actividades que suman créditos. Tres coinciden con este proyecto: un presupuesto en AWS Budgets, un prompt en la zona de pruebas de Bedrock (prueba ahí Nova 2 Lite) y una función Lambda con URL, que es justo lo que se despliega aquí.

**Despliegue.** Abre AWS CloudShell, la terminal de la consola, en `eu-central-1`. Ya trae Python, SAM y las credenciales de tu usuario:

```bash
git clone https://github.com/AngelorumCSE/agente-voz-soporte.git
cd agente-voz-soporte
read -rs CABECERA_SECRETA && export CABECERA_SECRETA   # pega la cabecera; no se ve ni queda en el historial
python3 backend/construir_indice.py                   # embeddings de Titan para los 103 fragmentos
sam deploy --template-file infra/template.yaml --stack-name agente-voz-soporte \
  --resolve-s3 --capabilities CAPABILITY_IAM --no-confirm-changeset \
  --parameter-overrides CabeceraSecreta="$CABECERA_SECRETA"
URL_API=$(aws cloudformation describe-stacks --stack-name agente-voz-soporte \
  --query "Stacks[0].Outputs[?OutputKey=='UrlApi'].OutputValue" --output text)
echo "$URL_API"
```

El código solo usa boto3, que ya viene en el entorno de Lambda, así que `sam deploy` lo empaqueta tal cual y no hace falta `sam build`. Apunta la URL en `URL_API` de tu `.env`.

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
2. Crea una clave de la API en la configuración de la cuenta, con permiso para los agentes, y ponla en `ELEVENLABS_API_KEY` de tu `.env`.
3. Instala la CLI: `npm install -g @elevenlabs/cli`.
4. Sube el secreto, las dos herramientas y el agente:

   ```bash
   python -m agente.preparar --prompt v1 --publicar
   ```

   El guion guarda la cabecera como secreto de ElevenLabs, apunta las herramientas a tu `URL_API` y escribe los identificadores en `agente/*.json`. Haz commit de esos cambios: así la configuración del agente queda versionada.

5. En el panel de ElevenLabs, abre «Asistente de Tervalia». El selector del LLM enseña el coste estimado de cada modelo: el elegido, `gemini-3.5-flash-lite`, es de los baratos. Si cambias la voz o el modelo en el panel, tráete el cambio al repositorio con `cd agente && elevenlabs agents pull --update --sparse`.
6. Prueba primero por texto, que gasta cuota pero no minutos de llamada. Después haz dos o tres llamadas de voz y apunta lo que falle: cifras mal dichas, interrupciones, silencios largos, palabras que no entiende.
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
gh variable set AWS_REGION --body eu-central-1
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

Graba la pantalla con sonido mientras haces una llamada de 60 a 90 segundos desde el panel, en la que el agente resuelve una duda y abre una incidencia. Guárdala como `demo/llamada.mp4` y enlázala en el README, en «Grabación».

## Si algo no sale

| Problema | Qué hacer |
|---|---|
| Bedrock no deja usar Titan o Nova en tu cuenta | Mira el mensaje de error en la página de Bedrock de la consola. Mientras se resuelve, despliega con `ModoBusqueda=palabras` (el índice, con `--sin-embeddings`) y deja el juez para más adelante: las pruebas de ElevenLabs ya traen su propio evaluador. |
| No puedes crear el rol de GitHub con OIDC | Despliega siempre desde CloudShell y lanza allí la evaluación: `pip3 install --user -r requirements.txt`, la clave con `read -rs ELEVENLABS_API_KEY && export ELEVENLABS_API_KEY` y después `lanzar_pruebas` y `juez`. GitHub Actions se queda con las pruebas de PyTest, que no necesitan la nube. |
| GitHub no puede asumir el rol | Comprueba el «sub» con `gh api repos/AngelorumCSE/agente-voz-soporte/actions/oidc/customization/sub` y que coincide con el parámetro `SujetoGithub`. |
| Se acaba la cuota de ElevenLabs | Espera al mes siguiente y mientras tanto avanza con el README, el juez y las etiquetas. |
| Se acaban los seis meses o los créditos de AWS | La API se apaga. El proyecto sigue valiendo si la grabación y los resultados están en el repositorio. |
| Se escapa una clave en un commit | Anúlala en el servicio y crea otra. Borrar el commit no basta. |
