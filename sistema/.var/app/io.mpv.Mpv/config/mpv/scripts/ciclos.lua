-- ciclos.lua — uma tecla por EIXO, ciclando as opcoes daquele eixo.
--
-- Pedido do usuario em 01/09/2026: "me incomoda ter que ficar clicando F1, F2
-- para uma mesma categoria". Antes eram 11 teclas em 4 eixos; agora sao 4.
-- A tecla anuncia no OSD qual item entrou e quantos existem, entao nao e
-- preciso lembrar a lista — so apertar de novo ate chegar no que quer.
--
-- Shift+<tecla> anda para tras no mesmo eixo.

local mp = require 'mp'

-- Aplicar um perfil de cor: limpar a lista de shaders ANTES, toda vez, porque um
-- perfil com 'glsl-shaders=' deixa a lista como [""], nao vazia (medido em
-- 31/08/2026). So 'change-list clr' zera de verdade.
local function cor(perfil)
  return function()
    mp.commandv("change-list", "glsl-shaders", "clr", "")
    if perfil then mp.commandv("apply-profile", perfil) end
  end
end

local function perfil(nome)
  return function() mp.commandv("apply-profile", nome) end
end

local function prop(nome, valor)
  return function() mp.set_property(nome, valor) end
end

local function hz(taxa)
  return function()
    mp.commandv("run", "flatpak-spawn", "--host", os.getenv("HOME") .. "/.local/bin/hz", taxa)
  end
end

-- ============================================================
--  OS EIXOS
--  O item 1 de cada lista e o estado em que o player ABRE, para
--  que o indice inicial (1) nao minta sobre o que esta no ar.
-- ============================================================

local eixos = {
  {
    tecla = "F1", nome = "IMAGEM",
    itens = {
      {"cru",    "sem shader, sem ajuste — referencia",       cor(nil)},
      {"frio",   "sombra ao teal, praticas ao ambar",         cor("cor-frio")},
      {"quente", "cena inteira para o ambar",                 cor("cor-quente")},
      {"vivo",   "satura protegendo o tom de pele",           cor("cor-vivo")},
    },
  },
  {
    tecla = "F2", nome = "AUDIO",
    itens = {
      {"surround-amplo-48k",    "HRTF SADIE 48k, traseiros abertos, sem reamostragem (padrao)", perfil("surround-amplo-48k")},
      {"surround-amplo-48k-eq", "HRTF SADIE 48k + AutoEq do fone supra (modelo irmao)",        perfil("surround-amplo-48k-eq")},
      {"surround-amplo",        "HRTF MIT 44,1k, traseiros abertos",                           perfil("surround-amplo")},
      {"surround-suave",        "HRTF MIT 44,1k, traseiros discretos",                         perfil("surround-suave")},
      {"estereo",               "downmix direto, sem surround — referencia",                   perfil("estereo")},
    },
  },
  {
    tecla = "F3", nome = "GEOMETRIA",
    itens = {
      {"original",  "proporcao correta (com barras, se houver)", prop("video-aspect-override", "-1")},
      {"16:9",      "preenche esticando 12,5% na vertical",      prop("video-aspect-override", "16:9")},
    },
  },
  {
    tecla = "F4", nome = "TV",
    itens = {
      {"60 Hz",     "padrao de reproducao fluido",   hz("60")},
      {"23,976 Hz", "cadencia de cinema (24p)",      hz("24")},
    },
  },
}

for _, eixo in ipairs(eixos) do
  local i = 1                                  -- item 1 = estado em que abriu
  local n = #eixo.itens

  local function ir(passo)
    i = ((i - 1 + passo) % n) + 1
    local item = eixo.itens[i]
    item[3]()
    mp.osd_message(
      string.format("%s   %d/%d   %s\n%s", eixo.nome, i, n, item[1], item[2]), 2500 / 1000)
  end

  mp.add_key_binding(eixo.tecla,          "ciclo-" .. eixo.nome,      function() ir(1) end)
  mp.add_key_binding("Shift+" .. eixo.tecla, "ciclo-" .. eixo.nome .. "-volta", function() ir(-1) end)
end
