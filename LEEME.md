# Guía de Instalación: S.I.V.A (Sistema de Inteligencia y Vigilancia Autónoma)

Esta guía te ayudará a instalar y configurar todo el entorno necesario para ejecutar S.I.V.A en una laptop o computadora con Windows.

> [!IMPORTANT]
> El módulo de `dlib` y `face_recognition` suele dar problemas de compatibilidad en Windows si no se tienen instaladas las herramientas de compilación de C++. Para evitar esto, el proyecto utiliza un archivo precompilado de **Python 3.9**. Por lo tanto, **es obligatorio instalar Python 3.9 específicamente**.

---

## 1. Instalación de Software Base

### 1.1 Servidor de Base de Datos (XAMPP)
El sistema utiliza MySQL como base de datos.
1. Descarga e instala [XAMPP para Windows](https://www.apachefriends.org/es/index.html).
2. Durante la instalación, asegúrate de dejar marcado el componente **MySQL**.
3. Abre el **XAMPP Control Panel** e inicia el módulo **MySQL** haciendo clic en "Start". (Debe mostrarse en verde).

### 1.2 Python 3.9 (Requisito estricto)
1. Descarga [Python 3.9.13 (Instalador de Windows 64-bits)](https://www.python.org/downloads/release/python-3913/).
2. Ejecuta el instalador.
3. **Paso crítico:** En la primera pantalla del instalador, MARCA la casilla inferior que dice **"Add Python 3.9 to PATH"** antes de presionar *Install Now*.

---

## 2. Configuración de la Base de Datos Local

Debemos crear el esquema y llenar las bases de datos para S.I.V.A:

1. Abre tu navegador y ve a [http://localhost/phpmyadmin](http://localhost/phpmyadmin)
2. Ve a la pestaña **Bases de datos** (Databases).
3. Escribe `sacp_db` y da clic a **Crear**.
4. Haz clic en la pestaña **SQL**.
5. Abre el archivo `sacp_db_schema.sql` (que viene incluido en el proyecto) en un bloc de notas, copia todo su contenido y pégalo en la ventana de SQL de phpMyAdmin. Haz clic en **Continuar** (Go) para crear todas las tablas base.

---

## 3. Instalación de Dependencias del Proyecto

Abre la terminal de Windows (`cmd` o `PowerShell`) o la terminal de Visual Studio Code dentro de la carpeta del proyecto y ejecuta estos comandos en orden:

### 3.1 Actualizar pip
```bash
python -m pip install --upgrade pip
```

### 3.2 Instalar Flask, dependencias de base de datos y procesamiento de imagen
```bash
pip install flask mysql-connector-python opencv-python numpy
```

### 3.3 Instalar los motores de Detección Facial
Dado que compilar Dlib desde 0 requiere herramientas pesadas de Visual Studio, instalaremos el archivo `.whl` que ya está en la carpeta:

```bash
# 1. Instalar el precompilado de Dlib para Python 3.9:
pip install dlib-19.22.99-cp39-cp39-win_amd64.whl

# 2. Instalar face_recognition:
pip install face-recognition
```



## 4. ¡Ejecutar S.I.V.A!

Finalmente, arranca la API backend y el servidor:

```bash
python app.py
```

Si todo está correcto, deberías ver un mensaje en la terminal diciendo: `Iniciando servidor de API Flask (MySQL)...`.

¡Listo! Para usarlo abre tu navegador y entra en:
[http://localhost:5000](http://localhost:5000)

*(Nota de Seguridad: El archivo SQL generó automáticamente el acceso por defecto para la IP `127.0.0.1` en la tabla `Terminales_Acceso` para que puedas probar el sistema desde la misma computadora en la que desarrollas sin que el Login bloquee el acceso. Para habilitar otras computadoras en la red, deberás registrar sus IPs en esa tabla).*
