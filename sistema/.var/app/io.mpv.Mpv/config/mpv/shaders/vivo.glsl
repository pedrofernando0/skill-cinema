//!HOOK MAIN
//!BIND HOOKED
//!DESC cor-vivo: satura o que esta sem cor, protege pele, luminancia preservada

// A paleta que motivou o perfil mediu SATAVG 11 a 37 numa escala de 1023: quase
// sem cor. Saturacao global apenas estoura a pele; aqui o ganho e maior nos
// pixels menos saturados (vibrance) e reduzido perto do matiz de pele.

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

vec4 hook() {
    vec4 c = HOOKED_tex(HOOKED_pos);
    float l = dot(c.rgb, LUMA);

    float mx = max(c.r, max(c.g, c.b));
    float mn = min(c.r, min(c.g, c.b));
    float sat = mx - mn;

    // vibrance: quem ja tem cor ganha pouco, quem nao tem ganha muito
    float ganho = 1.15 * (1.0 - smoothstep(0.0, 0.35, sat));

    // protecao de pele: laranja-avermelhado com R dominante e B baixo
    float pele = clamp((c.r - c.b) * 2.2, 0.0, 1.0)
               * clamp((c.r - c.g) * 3.0, 0.0, 1.0);
    ganho *= 1.0 - 0.7 * pele;

    vec3 o = mix(vec3(l), c.rgb, 1.0 + ganho);
    float l2 = dot(o, LUMA);
    o *= (l2 > 1e-4) ? (l / l2) : 1.0;

    c.rgb = clamp(o, 0.0, 1.0);
    return c;
}
