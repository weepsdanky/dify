import subprocess
import unittest
from pathlib import Path


class VariableDeduplicationTest(unittest.TestCase):
    def test_variable_names(self):
        source = Path("web/utils/var.ts").read_text(encoding="utf-8")
        helpers = source[source.index("export const hasDuplicateStr") : source.index("export const basePath")]
        script = r"""
import assert from 'node:assert/strict'
import { stripTypeScriptTypes } from 'node:module'
import { readFileSync } from 'node:fs'

const source = readFileSync(0, 'utf8')
const constants = `
const MAX_VAR_KEY_LENGTH = 30
const CONTEXT_PLACEHOLDER_TEXT = '{{context}}'
const HISTORY_PLACEHOLDER_TEXT = '{{history}}'
const QUERY_PLACEHOLDER_TEXT = '{{query}}'
const PRE_PROMPT_PLACEHOLDER_TEXT = '{{pre_prompt}}'
`
const code = stripTypeScriptTypes(constants + source)
const { hasDuplicateStr, getVars } = await import('data:text/javascript,' + encodeURIComponent(code))
const names = ['constructor', 'toString', '__proto__', 'valueOf', 'hasOwnProperty', 'name']
assert.equal(hasDuplicateStr([]), false)
assert.equal(hasDuplicateStr([...names, '']), false)
for (const name of [...names, '']) {
  assert.equal(hasDuplicateStr([name, 'other', name]), true, JSON.stringify(name))
}
assert.deepEqual(getVars(''), [])
assert.deepEqual(getVars('{{}} {{123}}'), [])
assert.deepEqual(getVars('{{constructor}} {{name}} {{toString}} {{constructor}} {{__proto__}} {{name}} {{valueOf}} {{hasOwnProperty}} {{__proto__}}'), ['constructor', 'name', 'toString', '__proto__', 'valueOf', 'hasOwnProperty'])
assert.deepEqual(getVars('{{name}} {{Name}} {{name}}'), ['name', 'Name'])
"""
        result = subprocess.run(
            ["node", "--experimental-strip-types", "--input-type=module", "-e", script],
            input=helpers,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
