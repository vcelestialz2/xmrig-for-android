# Lumbre para Android

El paquete incluye el proyecto de Android y Lumbre.pyz, un programa Python para abrir la interfaz en el navegador local. Falta compilar y probar la APK en un dispositivo. No se verificaron la conectividad al pool ni los pagos.

## Uso con Termux

Necesitás un Android ARM64 con Termux y acceso a internet. Descomprimí el ZIP en Descargas para que quede la carpeta Download/Lumbre. En Termux ejecutá una vez

    termux-setup-storage
    bash ~/storage/downloads/Lumbre/termux.sh

Concedé el acceso a Descargas al solicitarlo. El instalador usa Python y, si falta XMRig, descarga el código oficial y lo compila en el teléfono. Esto consume tiempo, almacenamiento y batería. Después podés abrir la app con

    python ~/Lumbre.pyz

Mantené Termux abierto. Si el navegador no se abre, copiá la URL local que aparece en Termux. Pegá la dirección pública de Monero, revisá el destino y tocá **Iniciar minería**. Para terminar tocá **Detener minería** y luego Ctrl+C en Termux. El panel intenta detener el motor al ocultarse y tras 12 segundos sin recibir consultas. Android puede suspender procesos, por lo que conviene detener manualmente antes de salir. Esta variante no mide la temperatura.

## APK de prueba

El proyecto usa Android 8 o superior y ARM64. La interfaz se incluye dentro de la aplicación. Python controla la sesión y XMRig ejecuta RandomX. Para generar una APK de depuración en un repositorio propio, copiá el contenido de Lumbre en la raíz, incluida la carpeta oculta .github. En GitHub elegí **Actions → Lumbre Android → Run workflow**. Si termina correctamente, descargá el artefacto **Lumbre-Android-arm64** y extraé Lumbre.apk. El flujo no se ha ejecutado aquí. Cada entorno nuevo puede generar otra clave de depuración.

La APK solicita Internet, pausa al salir de primer plano y en Android 10 o superior solicita detenerse si el sistema informa temperatura grave. Mantené el teléfono ventilado y detené la sesión si se calienta.

## Datos y comprobaciones

- Se admite el formato de 95 caracteres de direcciones principales y subdirecciones de Monero. La comprobación es de formato, sin verificar la suma de control ni la titularidad. No uses la semilla ni claves privadas.
- MoneroOcean recibe la dirección pública y la IP al iniciar. El motor usa gulf.moneroocean.stream, puerto TLS 20128, modo ligero y un hilo. XMRig destina el 1 % del tiempo a sus desarrolladores.
- H/s indica cálculos por segundo. Aceptadas y rechazadas son resultados informados por el pool, no monedas ni pagos. Un teléfono puede tardar mucho en enviar un resultado y no hay ganancias garantizadas.
- Para verificar localmente ejecutá `python test_lumbre.py -v`. La prueba con XMRig usa `--dry-run`. Para reconstruir el archivo ejecutá `python package.py`.
- Fuentes de terceros descargadas al compilar [XMRig](https://github.com/xmrig/xmrig/tree/v6.26.0), [libuv](https://github.com/libuv/libuv) y [OpenSSL](https://github.com/openssl/openssl). Antes de redistribuir una APK revisá sus licencias, incluida la GPL de XMRig.
