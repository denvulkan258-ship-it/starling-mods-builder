# Sunrise Mod Mappings — design v2

> Objetivo: **um único arquivo** que contenha tudo o que é preciso para escrever um mod
> para uma build do Sunrise/Starling, organizado e detalhado o bastante para que qualquer
> agente de programação produza código que compila de primeira — sem caçar crate por crate.

Build de referência: `8eb271b31629aa7941618596b70ca93fc576fcb5` (Sunrise v0.9.1).

---

## 1. Diagnóstico do que já existe

`starling-mods-builder/SUNRISE-DEV-MAPPINGS.json` (5 MB):

- 7.168 símbolos do rustdoc: `kind`, `path`, `signature`, `source`.
- Um guia em prosa de 2,6 MB embutido.
- **Falta**: lado (server/client), contrato (listen/cancel/collect/replace), campos mutáveis
  do evento, qual host cada hook recebe, parts, receitas de tarefa, armadilhas.
- `source` é `null` em muitos símbolos (rustdoc sem span) → sem doc.
- Arquivo único JSON monolítico: não é endereçável por linha; carregar tudo é caro.
- A prosa não é consultável por tarefa ("como adiciono um bloco com comportamento?").

Conclusão: é um **dump**, não um mappings. A v2 mantém a completude e adiciona a
semântica que evita erro.

---

## 2. Princípios

1. **Um arquivo, uma build, um hash.** O cabeçalho declara o pin e o sha256 do conteúdo.
2. **Endereçável por linha.** Um registro por linha, `id` como primeira chave. O agente
   faz `grep '^hook:camera_position'` e lê 1 linha, não 5 MB.
3. **Gerado, nunca mantido à mão.** Fonte da verdade: catálogo do `sunrise-mod-api-gen`
   (metadados dos hooks), rustdoc JSON (tipos e assinaturas), áreas de host, regras de
   manifesto/pacote. Só `recipe`, `pitfall` e `example` são escritos à mão — e validados.
4. **Vocabulário fechado.** Se um símbolo não está no arquivo, ele **não existe**. É o
   antídoto exato para os 9 mods que falharam com `CameraPoseEvent`, `RunModCommandEvent`,
   `GuiRenderPostEvent` etc.
5. **Em camadas.** `meta` + índice (~250 KB) para orientação; detalhe sob demanda.

---

## 3. Formato

- Arquivo: `sunrise-8eb271b3.map.jsonl` (UTF-8, JSON Lines).
- 1º registro: `meta`. Depois: registros `ix:*` (índice). Depois: detalhe, ordenado por id.
- Ids estáveis e greppáveis: `tipo:nome` (`hook:`, `event:`, `type:`, `host:`, `part:`,
  `registrar:`, `manifest:`, `package:`, `recipe:`, `pitfall:`, `example:`).
- Sem pretty-print; chaves curtas só onde não custa legibilidade (`k` = kind).
- Tamanho estimado: 3,5–4 MB no total; índice + receitas < 300 KB.

### Registro `meta`

```json
{"id":"meta","k":"meta","format":"sunrise-mod-mappings","format_version":2,
 "sunrise":"8eb271b31629aa7941618596b70ca93fc576fcb5","rustc":"1.99.1",
 "counts":{"hook":769,"event":0,"type":1576,"host":0,"part":0,"recipe":0,"pitfall":0},
 "sha256_details":"…","generator":"sunrise-mappings 2.0.0",
 "note":"closed vocabulary: an id absent here does not exist in this build"}
```

### Registro `hook` (o mais importante)

```json
{"id":"hook:camera_position","k":"hook","name":"camera_position",
 "sig":"fn camera_position(partial: f32, position: &mut mod_api::CameraPosition);",
 "side":"client","contract":"listen","cancellable":false,"dispatch":"flat",
 "receiver":"read","params":[["partial","f32"],["position","&mut CameraPosition"]],
 "out":null,"host":null,"phase":null,"part":null,"version":1,
 "neoforge":"none (vanilla Camera.setPosition; NeoForge has no camera position event)",
 "event":"event:CameraPosition","doc":"Render-only world-space camera position …",
 "notes":"…","example":"example:camera-position-clamp"}
```

Campos com semântica verificada pelo compilador: `side`, `contract`, `cancellable`,
`dispatch`, `out` (campo que o hook escreve), `host`, `phase`, `part`, `version`.

### Registro `event`

```json
{"id":"event:CameraPosition","k":"event","type":"CameraPosition","non_exhaustive":true,
 "fields":[{"name":"position","ty":"Vec3","mut":true,"note":"set() recusa não-finito"},
           {"name":"partial","ty":"f32","mut":false}],
 "codec":null,"doc":"…"}
```

`mut` é o que separa "posso alterar" de "só leitura" — hoje isso está só na prosa.

### Registro `type`

```json
{"id":"type:ItemStack","k":"type","kind":"struct","sig":"pub struct ItemStack { … }",
 "fields":[["id","ItemId"],["count","u32"]],"derives":["Clone","Wire"],
 "wire":true,"doc":"…","module":"mod_api"}
```

### Registro `host`

```json
{"id":"host:ServerHost.player","k":"host","trait":"ServerHost","method":"player",
 "side":"server","sig":"fn player(&self, id: PlayerId) -> Option<PlayerRef>",
 "server_only":true,"tiers":["Game"],"doc":"…"}
```

### Registro `part`

```json
{"id":"part:BlockPart","k":"part","trait":"BlockPart","target":"block type",
 "methods":["hook:block_part.has_analog_output","hook:block_part.analog_output"],
 "register":"Registrar::block_part","attr":"#[mod_api::sunrise_part]","doc":"…"}
```

### Registro `manifest` / `package`

```json
{"id":"manifest:native.sunrise","k":"manifest","section":"native","field":"sunrise",
 "type":"build pin","required":true,"default":null,
 "validation":"deve existir no SDK; build diferente = .so recusado","doc":"…"}
```

```json
{"id":"package:zip.paths","k":"package","rule":"path",
 "accept":"relativo, '/', sem '..', sem fim '.' ou espaço","refuse":"symlink, executável, MZ, #!","doc":"…"}
```

### Registro `recipe` (a peça que faltava)

```json
{"id":"recipe:block-with-behavior","k":"recipe","task":"dar comportamento a um bloco",
 "needs":["type:BlockPart","hook:block_part.analog_output","registrar:block_part",
          "manifest:id","package:layout"],
 "steps":["declare data/<id>/sunrise/block/<nome>.json","impl BlockPart",
          "registre em Hooks::register com r.block_key(…)","cargo sunrise-mod check"],
 "skeleton":"example:block-part-gauge","check":"cargo sunrise-mod check","doc":"…"}
```

### Registro `pitfall` (erros reais viram conhecimento)

```json
{"id":"pitfall:invented-event-name","k":"pitfall",
 "symptom":"unresolved import `mod_api::CameraPoseEvent`",
 "cause":"nome inventado; a API tem CameraPositionEvent",
 "fix":"use hook:camera_position e event:CameraPosition",
 "seen_in":["third_person_camera","spatial_gui"]}
```

```json
{"id":"pitfall:widgets-module","k":"pitfall",
 "symptom":"unresolved import `mod_api::client::widgets::Outcome`",
 "cause":"não existe módulo de widgets nesta build",
 "fix":"usar os tipos de screen/HUD listados em recipe:client-screen",
 "seen_in":["navis_camera","blazematica","carryon"]}
```

### Registro `example`

```json
{"id":"example:camera-position-clamp","k":"example","title":"…","compiles":true,
 "uses":["hook:camera_position","event:CameraPosition"],"code":"…"}
```

---

## 4. Geração (reprodutível, offline)

| Passo | Fonte | Produz |
|---|---|---|
| 1 | `sunrise-mod-api-gen` → `Catalog` | `hook`, `part`, metadados (side, contract, out, host, phase, neoforge, version, doc, notes) |
| 2 | `rustdoc --output-format json -p sunrise-mod-api` | `type`, `event`, assinaturas, campos, derives |
| 3 | `host::Area` (98 arquivos) | `host` com lado, tiers, `server_only` |
| 4 | `docs/modding/src/reference/manifest.md` + `sunrise_mod_package` | `manifest`, `package` |
| 5 | curadoria | `recipe`, `pitfall`, `example` |
| 6 | merge + ordenação estável | um `.jsonl`, `meta` primeiro, sha256 |

Emissor: binário no repo do SDK (`--bin sunrise-mappings`) para não divergir nunca.
Fallback offline: script que parte do dump atual e enriquece com o catálogo.

---

## 5. Validação (é o que dá autoridade)

1. **Cobertura**: todo item público do rustdoc tem registro; todo hook do catálogo tem
   registro; contagens do `meta` batem. Divergência = CI vermelho.
2. **Exemplos compilam**: cada `example` entra num crate sintético contra o SDK pinado.
3. **Receitas**: todo id em `needs`/`uses` existe.
4. **Sem drift**: regenerar e comparar; o arquivo commitado tem que ser o gerado.
5. **Pitfalls**: cada `pitfall` tem um caso negativo que reproduz o erro citado.

---

## 6. Protocolo do agente

1. Ler `meta` + `ix:*` (≤ 250 KB).
2. Escolher uma `recipe` para a tarefa.
3. `grep '^hook:camera_position'` para o detalhe exato.
4. Escrever código **somente** com ids presentes no arquivo.
5. Validar: `cargo sunrise-mod check` (ou o builder offline).
6. Se faltar um símbolo: **parar** — não inventar; o símbolo não existe nesta build.

Ferramenta de apoio (opcional): `sunrise-map show <id>`, `find <regex>`, `recipe <tarefa>`,
`check <arquivo.rs>` (confere cada `mod_api::X` contra o mappings).

---

## 7. O que fazer com o dump atual

- Aproveitar os 7.168 símbolos como base de `type` (passo 2 já feito).
- Quebrar o guia de 2,6 MB em `recipe` + `pitfall` + `doc` por id.
- Descartar a duplicação: o `.md` passa a ser **gerado** a partir do `.jsonl`
  (visão humana), nunca a fonte.

---

## 8. Decisões em aberto

1. Formato: JSONL (recomendado) × JSON único × Markdown.
2. Escopo: só native, ou native + content (JSON de bloco/item/recipe)?
3. Idioma: identificadores/assinaturas em inglês (obrigatório) + prosa em PT-BR?
4. Onde mora: `starling-mods-builder` (onde está o dump) × repo do fork × repo próprio.
5. Nome/versão: `sunrise-<pin>.map.jsonl`, versionado pelo pin.

---

## 9. Implementado (16/12/2026)

- Arquivo: `sunrise-8eb271b3.map.jsonl` — 5,09 MB, 11.681 registros.
- Conteúdo: 835 hooks (com assinatura real do trait gerado, lado, contrato, host, evento),
  577 eventos (campos com `mut`), 1.534 métodos de host em áreas + 4 traits públicos,
  7 parts, 8.680 símbolos (type/fn/variant/const/trait/field), 8 receitas, 10 armadilhas,
  3 exemplos, 7 campos de manifesto, 7 regras de pacote, 7 índices `ix:*`.
- Validação: 0 referências quebradas; 3/3 exemplos compilam contra o SDK no builder local.
- Gerador: `scripts/gen-mappings.py` (offline, stdlib only). Validador: `--check`.
- Exemplos: `scripts/validate-examples.py`; validação dos `.so`: `scripts/verify-so.py`.
- Consulta: `grep '^hook:player_logged_in' sunrise-8eb271b3.map.jsonl`,
  `grep '"k":"recipe"' sunrise-8eb271b3.map.jsonl`.
