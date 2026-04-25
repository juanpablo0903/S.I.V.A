-- ==========================================================
-- SACP (Sistema de Control de Acceso Perimetral)
-- Script de Creación de Base de Datos MySQL (XAMPP)
-- ==========================================================

-- Crear la base de datos si no existe
CREATE DATABASE IF NOT EXISTS sacp_db
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

-- Usar la base de datos
USE sacp_db;

-- ==========================================================
-- 1. Tabla Casa
-- Almacena la información de los residentes principales
-- ==========================================================
CREATE TABLE IF NOT EXISTS Casa (
    id_casa INT AUTO_INCREMENT PRIMARY KEY,
    nombre_residente VARCHAR(100) NOT NULL,
    telefono_whatsapp VARCHAR(20) NOT NULL COMMENT 'Para integración de notificaciones',
    
    -- Metadatos de auditoría opcionales (buena práctica)
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ==========================================================
-- 2. Tabla Persona
-- Tabla principal (entidad fuerte) para almacenar vectores 
-- faciales de residentes, staff o visitantes
-- ==========================================================
CREATE TABLE IF NOT EXISTS Persona (
    id_persona INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    vector_facial LONGTEXT NOT NULL COMMENT 'Almacena el array JSON de 128/512 puntos biométricos (embedding)',
    tipo_persona ENUM('Residente', 'Staff', 'Visitante', 'Lista_Negra') NOT NULL,
    id_casa INT NULL COMMENT 'Puede ser NULL si la persona es Staff u otro rol independiente',
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Definición de la Llave Foránea hacia Casa
    CONSTRAINT fk_persona_casa
        FOREIGN KEY (id_casa)
        REFERENCES Casa(id_casa)
        ON UPDATE CASCADE
        ON DELETE RESTRICT -- Usamos RESTRICT para evitar borrar una casa por error si hay personas ligadas
) ENGINE=InnoDB;

-- ==========================================================
-- 3. Tabla Staff (Especialización 1:1)
-- ==========================================================
-- COMENTARIO ARQUITECTURAL: Relación 1:1 con la tabla Persona.
-- Se asegura la relación 1:1 con la restricción UNIQUE en la
-- columna "id_persona". De este modo, una persona (registrada 
-- en la tabla Persona como 'Staff') tendrá, como máximo, 
-- UN solo registro en esta tabla con sus detalles de empleado.
-- ==========================================================
CREATE TABLE IF NOT EXISTS Staff (
    id_staff INT AUTO_INCREMENT PRIMARY KEY,
    id_persona INT NOT NULL UNIQUE,       -- UNIQUE asegura la relación 1:1
    empresa VARCHAR(100) NULL,
    hora_inicio TIME NULL,
    hora_fin TIME NULL,
    
    -- Definición de la Llave Foránea hacia Persona
    CONSTRAINT fk_staff_persona
        FOREIGN KEY (id_persona) 
        REFERENCES Persona(id_persona)
        ON UPDATE CASCADE
        ON DELETE CASCADE -- Si se elimina a la persona en la tabla principal, cascada borra su registro de staff
) ENGINE=InnoDB;

-- ==========================================================
-- 4. Tabla Camara
-- ==========================================================
CREATE TABLE IF NOT EXISTS Camara (
    id_camara INT AUTO_INCREMENT PRIMARY KEY,
    ubicacion_fisica VARCHAR(100) NOT NULL,
    estado ENUM('Activa', 'Inactiva') DEFAULT 'Activa'
) ENGINE=InnoDB;

-- ==========================================================
-- 5. Tabla Deteccion (Transaccional)
-- Registra cada evento en el cual una cámara reconoce a alguien
-- ==========================================================
CREATE TABLE IF NOT EXISTS Deteccion (
    id_deteccion INT AUTO_INCREMENT PRIMARY KEY,
    id_persona INT NOT NULL,
    id_camara INT NOT NULL,
    fecha_hora DATETIME DEFAULT CURRENT_TIMESTAMP,
    path_imagen VARCHAR(255) NULL COMMENT 'Ruta local o URL en la nube de la foto de evidencia',
    
    -- Definición de Llaves Foráneas
    CONSTRAINT fk_deteccion_persona
        FOREIGN KEY (id_persona) 
        REFERENCES Persona(id_persona)
        ON UPDATE CASCADE
        ON DELETE CASCADE, -- Si se borra la persona, se borra su historial de detecciones
        
    CONSTRAINT fk_deteccion_camara
        FOREIGN KEY (id_camara) 
        REFERENCES Camara(id_camara)
        ON UPDATE CASCADE
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ==========================================================
-- ÍNDICES DE SELECCIÓN RÁPIDA (Optimización)
-- ==========================================================
-- Estos índices mejoran la velocidad de búsqueda para dashboards
-- en tiempo real, donde filtramos frecuentemente por fecha o ID.
CREATE INDEX idx_fecha_hora ON Deteccion(fecha_hora);
CREATE INDEX idx_persona_deteccion ON Deteccion(id_persona);

-- ==========================================================
-- 6. Tabla Lista Negra
-- Registra individuos no deseados y las acciones a tomar por los guardias
-- ==========================================================
CREATE TABLE IF NOT EXISTS Lista_Negra (
    id_blacklist INT AUTO_INCREMENT PRIMARY KEY,
    id_persona INT NOT NULL,
    motivo_exclusion VARCHAR(255),
    nivel_riesgo ENUM('Alto', 'Medio', 'Precaucion'),
    instrucciones_guardia TEXT,
    CONSTRAINT fk_ln_persona FOREIGN KEY (id_persona) REFERENCES Persona(id_persona) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ==========================================================
-- 7. Tabla Terminales Acceso
-- Seguridad de inicio de sesión por IP para los distintos módulos
-- ==========================================================
CREATE TABLE IF NOT EXISTS Terminales_Acceso (
    id_terminal INT AUTO_INCREMENT PRIMARY KEY,
    ip_address VARCHAR(50) NOT NULL UNIQUE,
    rol ENUM('Admin', 'Guardia') NOT NULL,
    descripcion VARCHAR(255)
) ENGINE=InnoDB;

INSERT IGNORE INTO Terminales_Acceso (ip_address, rol, descripcion) VALUES
('192.168.1.100', 'Admin', 'Computadora Central Administrador (Cambiar por IP real)'),
('192.168.1.200', 'Guardia', 'Terminal Caseta de Guardia (Cambiar por IP real)'),
('127.0.0.1', 'Admin', 'Computadora Local Desarrollo');

-- Fin del Script
