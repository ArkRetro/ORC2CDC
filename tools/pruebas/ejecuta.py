"""ejecuta.py: todas las pruebas de tools/pruebas (Rev 3.9.14 (win_fuentes), docs/WINDOWS_FUENTES.md).
  python3 tools/pruebas/ejecuta.py [-v]
Variables: OR2_ESTRES (render del estres, 20000), OR2_ISO_PRUEBA (la ISO, para SYSTEM.CNF), OR2_MATRI
("entrada:referencia;..." para matricula.py sobre datos reales), OR2_LAMP (carpeta de datos, para lamparas_tunel.py). Sin ellas, esas pruebas se saltan."""
import os, sys, unittest
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
if __name__ == '__main__':
    r = unittest.TextTestRunner(verbosity=2 if '-v' in sys.argv else 1).run(unittest.defaultTestLoader.discover(AQUI, 'test_*.py', AQUI))
    sys.exit(0 if r.wasSuccessful() else 1)
