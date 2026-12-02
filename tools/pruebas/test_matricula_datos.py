"""matricula.py sobre datos reales (los del juego no van en el repositorio: se dan por variables de entorno) y el
resultado byte a byte igual al de una entrega anterior. OR2_MATRI="entrada1:referencia1;entrada2:referencia2": cada
entrada es una carpeta de datos de antes de la matricula y la referencia la salida de la entrega (solo los COCHE que
cambian). Se escribe en una carpeta temporal; las de entrada y referencia solo se leen."""
import filecmp, os, subprocess, sys, tempfile, unittest
from pathlib import Path
import comun


class MatriculaDatos(unittest.TestCase):
    def test_byte_a_byte(self):
        pares = [x.split(':', 1) for x in os.environ.get('OR2_MATRI', '').split(';') if ':' in x]
        if not pares: self.skipTest('sin OR2_MATRI (datos del juego)')
        for ent, ref in pares:
            with tempfile.TemporaryDirectory() as d:
                sal = Path(d) / 'salida con espacios ñ'
                r = subprocess.run([sys.executable, '-I', str(comun.TOOLS / 'matricula.py'), ent, str(sal), '--texto', 'BL-05-TE'],
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])
                a, b = sorted(os.listdir(ref)), sorted(os.listdir(sal))
                self.assertEqual(a, b)
                dif = [f for f in a if not filecmp.cmp(os.path.join(ref, f), sal / f, shallow=False)]
                print('\n  %s: %d coches, %d distintos de %s' % (ent, len(a), len(dif), ref))
                self.assertEqual(dif, [])


if __name__ == '__main__':
    unittest.main()
