//!HOOK MAIN
//!BIND HOOKED
//!DESC cor-frio: esfria a sombra, aquece a luz, luminancia preservada

// Separa as duas familias de cor de uma fotografia escura e quase sem cor, em
// vez de tingir a imagem inteira: a sombra (concreto, aco, corredor) vai para
// o teal institucional e as praticas de tungstenio ficam mais ambar. Alarga
// o contraste de cor sem mexer no brilho.
//
// A luminancia e renormalizada por pixel no fim: o A/B fica honesto, porque
// a variante mais clara ganha toda comparacao lado a lado.

const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);

vec4 hook() {
    vec4 c = HOOKED_tex(HOOKED_pos);
    float l = clamp(dot(c.rgb, LUMA), 0.0, 1.0);

    float sombra = 1.0 - smoothstep(0.0, 0.45, l);   // peso nas partes escuras
    float luz    = smoothstep(0.35, 0.9, l);         // peso nas altas

    vec3 g = vec3(1.0);
    g.r *= 1.0 - 0.22 * sombra + 0.11 * luz;
    g.g *= 1.0 + 0.05 * sombra;
    g.b *= 1.0 + 0.30 * sombra - 0.11 * luz;

    vec3 o = c.rgb * g;
    float l2 = dot(o, LUMA);
    o *= (l2 > 1e-4) ? (dot(c.rgb, LUMA) / l2) : 1.0;

    c.rgb = clamp(o, 0.0, 1.0);
    return c;
}
