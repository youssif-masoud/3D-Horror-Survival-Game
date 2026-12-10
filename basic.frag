#version 330 core
// Fragment shader: procedural tile pattern + flashlight spotlight + ambient + fog.
in vec3 vWorldPos;
in vec3 vNormal;
in vec3 vColor;
in vec3 vLocalPos;
in vec3 vLocalNormal;
flat in float vMaterial;
out vec4 FragColor;

uniform vec3  uCamPos;
uniform vec3  uCamDir;
uniform float uFlashlightPower;  // 0 = off, 1 = full (dims / flickers when the battery is low)
uniform vec3  uFlashlightColor;
uniform float uInnerCos;         // cos(inner angle): fully lit cone
uniform float uOuterCos;         // cos(outer angle): light fades to 0 here
uniform float uAmbient;
uniform float uFogDensity;
uniform float uCellSize;
#define MAX_LAMPS 24
uniform int   uLampCount;
uniform vec3  uLampPos[MAX_LAMPS];
uniform float uLampLevel[MAX_LAMPS];   // 0 = off ... 1 = full (flickers)
uniform vec3  uLampColor;
uniform float uLampRange;
uniform float uLampStrength;
uniform vec2  uResolution;
uniform float uTime;
uniform float uFear;                    // 0..1 monster threat: stronger vignette, grain, pulse
uniform sampler2DArray uTextures;       // one layer per material (wall, floor, ceiling, metal, wood)
uniform float uTexturesOn;             // 1 = use textures, 0 = flat colours + procedural lines
uniform float uTexScale;               // texture repeats per world unit
uniform float uHurt;             // 0..1 red flash when the monster hits you
uniform float uEmissive;         // >0 makes an object glow by itself (pickups, lamps, exit)

// Dark grid lines so flat colors look like floor tiles / wall panels (no texture files needed)
float gridLines(vec2 p)
{
    vec2 f = abs(fract(p) - 0.5);
    return 1.0 - smoothstep(0.46, 0.5, max(f.x, f.y));   // 1 inside tile, 0 on the seam
}

void main()
{
    vec3 N = normalize(vNormal);

    // --- surface colour: texture (box-projected from model-space position) or procedural lines
    vec3 an = abs(vLocalNormal);
    vec2 texUV = an.y > 0.5 ? vLocalPos.xz : (an.x > an.z ? vLocalPos.zy : vLocalPos.xy);
    float layer = max(floor(vMaterial + 0.5) - 1.0, 0.0);
    vec3 texel = texture(uTextures, vec3(texUV * uTexScale, layer)).rgb;   // sampled outside any branch (valid derivatives)
    vec3 albedo;
    if (vMaterial > 0.5 && uTexturesOn > 0.5)
    {
        albedo = texel * vColor * 1.7;                    // vertex colour tints the texture (red = locked door)
    }
    else
    {
        float tile;
        if (abs(N.y) > 0.5)
            tile = gridLines(vWorldPos.xz / uCellSize * 2.0);
        else
            tile = gridLines(vec2(vWorldPos.x + vWorldPos.z, vWorldPos.y) / uCellSize * 1.5);
        albedo = vColor * mix(0.55, 1.0, tile);
    }

    // --- flashlight (spotlight attached to the camera)
    vec3  toCam = uCamPos - vWorldPos;
    float dist  = length(toCam);
    vec3  L     = toCam / dist;
    float theta = dot(-L, normalize(uCamDir));                 // angle between beam axis and this pixel
    float cone  = smoothstep(uOuterCos, uInnerCos, theta);     // soft edge
    float diff  = max(dot(N, L), 0.0);
    float atten = 1.0 / (1.0 + 0.10 * dist + 0.05 * dist * dist);
    vec3 flash  = uFlashlightColor * cone * diff * atten * 3.0 * uFlashlightPower;

    // --- ceiling lamps (point lights; no shadows, so keep the range short)
    vec3 lamps = vec3(0.0);
    for (int i = 0; i < uLampCount; i++)
    {
        vec3 toLamp = uLampPos[i] - vWorldPos;
        float d = length(toLamp);
        if (uLampLevel[i] <= 0.0 || d > uLampRange) continue;
        float diff = max(dot(N, toLamp / d), 0.0);
        float fall = 1.0 - smoothstep(uLampRange * 0.35, uLampRange, d);
        lamps += uLampColor * uLampLevel[i] * diff * fall * uLampStrength / (1.0 + 0.25 * d * d);
    }

    vec3 color = albedo * (vec3(uAmbient) + flash + lamps) + vColor * uEmissive;

    // --- fog (exponential squared): far things fade into black
    float fog = exp(-pow(uFogDensity * dist, 2.0));
    color *= fog;

    // --- screen effects: vignette (pulses with a heartbeat when afraid) + film grain
    vec2 uv = gl_FragCoord.xy / uResolution;
    float d = length(uv - 0.5) * 1.414;
    float strength = 0.55 + 0.35 * uFear + 0.08 * uFear * sin(uTime * 8.0);
    color *= 1.0 - smoothstep(0.35, 1.0, d) * strength;
    float grain = fract(sin(dot(gl_FragCoord.xy + vec2(uTime * 60.0), vec2(12.9898, 78.233))) * 43758.5453);
    color = max(color + (grain - 0.5) * (0.035 + 0.05 * uFear), 0.0);

    color = mix(color, vec3(0.55, 0.0, 0.0), uHurt * 0.6);
    FragColor = vec4(color, 1.0);
}
