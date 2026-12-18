import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class ExportedEnvironmentTest(unittest.TestCase):
    def test_sync_preserves_exported_variables(self):
        docker = (Path.cwd() if __file__ == "<stdin>" else Path(__file__).resolve().parents[1]) / 'docker'
        original = (
            '# Preserve local settings\n'
            'export COMPOSE_PROFILES=qdrant,postgresql,collaboration\n'
            '  export\t TOKEN  =  part=local==  \n'
            '  export   SAME = part=shared== \n'
            'PLAIN=custom\n'
            'UNCHANGED=ok\n'
            'export_NAME=literal\n'
        )
        template = (
            'COMPOSE_PROFILES=weaviate,postgresql,collaboration\n'
            'TOKEN=part=default==\n'
            'SAME=part=shared==\n'
            'PLAIN=default\n'
            '  export  UNCHANGED = ok\n'
            'export_NAME=literal\n'
            'MISSING=new=value\n'
            '  export\tNEW_EXPORTED = another=value\n'
        )
        expected = original + '\n# New deployment inputs from .env.example\nMISSING=new=value\n  export\tNEW_EXPORTED = another=value\n'
        changes = {
            'COMPOSE_PROFILES': ('qdrant,postgresql,collaboration', 'weaviate,postgresql,collaboration'),
            'TOKEN': ('part=local==', 'part=default=='),
            'PLAIN': ('custom', 'default'),
        }

        for interpreter, filename in [('bash', 'dify-env-sync.sh'), (sys.executable, 'dify-env-sync.py')]:
            with TemporaryDirectory() as directory:
                root = Path(directory)
                env = root / '.env'
                env.write_bytes(original.encode())
                (root / '.env.example').write_bytes(template.encode())
                for iteration in range(2):
                    result = subprocess.run(
                        [interpreter, str(docker / filename)], cwd=root,
                        capture_output=True, text=True, check=True,
                    )
                    assert env.read_bytes() == expected.encode(), (filename, iteration, env.read_bytes())
                    output = re.sub(r'\x1b\[[0-9;]*m', '', result.stdout)
                    assert 'No additional local overrides found' in output, (filename, result.stderr)
                    assert 'Detected differences in 3 environment variables' in output, (filename, output)
                    rows = re.findall(
                        r'^\[\d+\] ([A-Za-z_][A-Za-z0-9_]*)\n'
                        r'  \.env \(current\) *: (.*)\n'
                        r'  \.env\.example \(recommended\) *: (.*)$',
                        output, re.MULTILINE,
                    )
                    assert {key: (current, recommended) for key, current, recommended in rows} == changes, (filename, output)


if __name__ == "__main__":
    unittest.main()
