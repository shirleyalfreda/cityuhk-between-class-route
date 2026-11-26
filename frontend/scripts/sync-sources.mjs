import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'

const here = fileURLToPath(new URL('.', import.meta.url))
const input = resolve(here, '../../data/sources.yaml')
const output = resolve(here, '../src/data/sources.generated.json')

// The M2 source register currently uses JSON syntax in a .yaml file.
const register = JSON.parse(readFileSync(input, 'utf8'))
const sources = Object.fromEntries(
  register.sources.map(({ source_id, title, url, verification_status, reliability_notes }) => [
    source_id,
    { title, url, verification_status, reliability_notes },
  ]),
)
mkdirSync(resolve(here, '../src/data'), { recursive: true })
writeFileSync(output, `${JSON.stringify(sources, null, 2)}\n`)
console.log(`Synced ${Object.keys(sources).length} sources to ${output}`)
