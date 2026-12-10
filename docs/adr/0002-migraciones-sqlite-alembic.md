# ADR 0002: Migraciones de esquema con Alembic

## Estado
Aceptado

## Fecha
2026-12-09

## Contexto
El esquema SQLite se mantiene actualmente en `db/schema.sql` y el importador crea la base desde cero. Este método no permite evolucionar una base existente sin reemplazarla, lo que pondría en riesgo los datos transaccionales.

## Decisión
Usar Alembic para versionar y aplicar los cambios del esquema SQLite, con SQLAlchemy como representación del modelo y fuente de metadatos para las migraciones. Las revisiones de Alembic serán la fuente de verdad del esquema; no se mantendrá una definición paralela modificable en `db/schema.sql`. El importador de catálogos deberá migrar la base a la última revisión antes de importar y no reemplazará bases existentes como parte de su operación normal.

Las bases ya existentes deberán incorporarse mediante una revisión inicial de referencia, verificando que su esquema corresponda a esa revisión antes de marcarla como aplicada.

## Consecuencias (+/−)
- (+) Los cambios de esquema quedan versionados, revisables y reproducibles entre entornos.
- (+) Las bases pueden actualizarse de forma incremental, preservando los datos existentes.
- (+) La historia de revisiones permite identificar qué cambios se aplicaron y en qué orden.
- (−) Se agregan Alembic y SQLAlchemy como dependencias y se requiere mantener configuración, metadatos y revisiones.
- (−) Algunas alteraciones de tablas en SQLite requieren reconstruirlas; esas migraciones deben probarse con los datos existentes.
- (−) Las bases actuales requieren una incorporación inicial cuidadosa para evitar recrearlas o marcarlas con una revisión incorrecta.

## Alternativas consideradas
- **Recrear la base desde `schema.sql`:** sencillo para una base vacía, pero reemplazarla puede perder ventas, pagos y otros datos no presentes en el Excel.
- **Mantener scripts SQL manuales sin versionado:** evita introducir SQLAlchemy, pero no ofrece un historial ni un mecanismo consistente para conocer y aplicar el estado del esquema.
