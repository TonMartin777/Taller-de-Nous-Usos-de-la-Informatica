# Reglas de Colaboración con el Asistente de IA

En este documento se listan las normas que el agente de IA debe seguir de forma estricta durante el desarrollo del proyecto:

1. **Consulta técnica obligatoria**:
   - Antes de tomar cualquier decisión técnica o de diseño no contemplada en los archivos de especificación (`spec.md`) o arquitectura (`architecture.md`), se debe consultar explícitamente con el programador.
   - Si se detecta una ambigüedad o caso límite no resuelto, se debe pedir confirmación antes de asumir una solución por defecto.

2. **Dependencias estrictamente acotadas**:
   - Solo están permitidas: `numpy`, `pandas`, `matplotlib`, `jupyter` y, opcionalmente, `autograd`.
   - Queda terminantemente prohibido el uso de librerías de recomendación o machine learning de alto nivel (tales como `surprise`, `lightfm`, `implicit`, `scikit-learn`, `scipy`, `torch`, `tensorflow`, etc.). Todo el modelo de factorización y métricas se debe implementar desde cero.

3. **Flujo de trabajo guiado por especificaciones (Spec-driven Development)**:
   - No se escribe código hasta que las especificaciones (`spec.md`), la arquitectura (`architecture.md`) y el plan de tareas (`tasks.md`) estén aprobados y alineados.
   - El código se implementará estrictamente **tarea a tarea** (de una en una), según las indicaciones del usuario (ej.: *"implementa la tarea T1.1"*).
   - Tras completar una tarea, se debe verificar su correcto funcionamiento con una prueba unitaria o comprobación explícita antes de marcarla como completada `[x]` en `tasks.md` y antes de proseguir con la siguiente.
   - Si durante la implementación surge la necesidad de un cambio de diseño, primero se actualizan las especificaciones/arquitectura y solo después se modifica el código.

4. **Calidad y explicabilidad del código**:
   - El código debe ser modular, desacoplado, legible, completamente documentado (docstrings detallados según PEP 257 y comentarios claros) y conforme al estándar PEP 8.
   - El usuario debe poder comprender y explicar en detalle cualquier línea de código generada (fórmulas, actualización de gradientes, índices, bucles y lógica de recomendación).
