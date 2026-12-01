//!HOOK MAIN
//!BIND HOOKED
//!DESC cor-quente: puxa a cena para ambar, luminancia preservada

// Direcao oposta ao cor-frio: em vez de separar as familias, leva tudo para
// o lado quente. Vale tanto por gosto quanto por conforto ocular de madrugada.
// O peso e maior nos medios e altas, para nao avermelhar o preto.

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

vec4 hook() {
    vec4 c = HOOKED_tex(HOOKED_pos);
    float l = clamp(dot(c.rgb, LUMA), 0.0, 1.0);
    float w = smoothstep(0.03, 0.6, l);

    vec3 g = vec3(1.0);
    g.r *= 1.0 + 0.24 * w;
    g.g *= 1.0 + 0.05 * w;
    g.b *= 1.0 - 0.26 * w;

    vec3 o = c.rgb * g;
    float l2 = dot(o, LUMA);
    o *= (l2 > 1e-4) ? (dot(c.rgb, LUMA) / l2) : 1.0;

    c.rgb = clamp(o, 0.0, 1.0);
    return c;
}
