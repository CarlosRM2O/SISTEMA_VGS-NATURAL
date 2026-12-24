# Mandamientos de GitHub — VGS-NATURAL

> **Regla de oro:** Nunca hacer `git push` directo a `main`. Todo cambio entra por una **rama corta** y un **Pull Request (PR)** revisado.

---

## 1. Rutina antes de empezar a trabajar

1. Verificar que tu espacio de trabajo esté limpio (si hay archivos modificados sin guardar, revísalos antes de cambiar de rama):
   ```powershell
   git status
   ```
2. Consultar cambios nuevos en GitHub sin modificar ningún archivo:
   ```powershell
   git fetch origin
   ```
3. Cambiar a la rama principal:
   ```powershell
   git checkout main
   ```
4. Descargar los cambios más recientes:
   ```powershell
   git pull origin main
   ```
5. Revisar los últimos 5 commits para ubicarte en el estado actual:
   ```powershell
   git log --oneline -n 5
   ```

---

## 2. Cuando ya te vas a poner a trabajar

1. Crear una rama corta desde tu `main` actualizado.
   - Prefijos recomendados: `feat/` para funciones nuevas, `fix/` para errores y `docs/` para documentación.
   - Ejemplo: `feat/12-catalogo-productos` o `docs/git-mandamientos`.
   ```powershell
   git checkout -b feat/12-catalogo-productos
   ```
2. Trabaja y haz los cambios que necesites.
3. Revisa qué archivos modificó el agente (o tú) antes de guardar:
   ```powershell
   git status
   git diff --stat
   ```
4. Corre las pruebas relacionadas para confirmar que todo funciona:
   ```powershell
   python -m pruebas.probar_modelo_pin
   python -m pruebas.probar_controlador_pin
   ```
   *(Ajusta el comando según el módulo que hayas tocado, y actualiza `docs/STATE.md` si corresponde.)*
5. Guarda tus cambios en la rama corta:
   ```powershell
   git add <archivos-que-modificaste>
   git commit -m "feat(productos): descripcion breve del cambio"
   ```
6. Sube tu rama a GitHub por primera vez:
   ```powershell
   git push -u origin feat/12-catalogo-productos
   ```

---

## 3. Si `main` avanzó mientras trabajabas y necesitas actualizar tu rama

Si tu socio subió cambios a `main` y necesitas probar tu rama con lo más reciente:

```powershell
git fetch origin
git merge origin/main
```

*(Si aparece un conflicto, resuélvelo en los archivos marcados, vuelve a correr las pruebas y haz `git add` + `git commit`.)*

---

## 4. Cuando el código está probado al 100% y listo para `main`

1. Sube tus últimos commits a tu rama en GitHub:
   ```powershell
   git push
   ```
2. Abre GitHub y haz clic en **Compare & pull request** (asegúrate de que la base sea `main` y la rama a comparar sea tu rama corta).
3. En la descripción del PR escribe `Closes #12` (reemplaza `12` por el número real del Issue, si aplica) y resume en 2 líneas qué hace el cambio y cómo se probó.
4. Revisen la pestaña **Files changed** para verificar que no se tocaron archivos indebidos.
5. Haz clic en **Squash and merge** (mantiene un historial limpio en `main`) y luego en **Delete branch** en GitHub.
6. Avisa por mensaje a tu socio que el PR ya está en `main`.

---

## 5. Limpieza local después del Merge

1. Vuelve a `main` y descarga el cambio ya integrado:
   ```powershell
   git checkout main
   git pull origin main
   ```
2. Borra tu rama local (se usa `-D` mayúscula porque *Squash and merge* crea un commit nuevo en `main`):
   ```powershell
   git branch -D feat/12-catalogo-productos
   ```
3. Limpia referencias locales de ramas ya borradas en GitHub:
   ```powershell
   git fetch --prune
   ```
