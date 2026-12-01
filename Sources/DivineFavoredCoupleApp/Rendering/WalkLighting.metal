#include <metal_stdlib>
#include "SwordLighting.metalh"
using namespace metal;

struct WalkPoint {
    float3 position [[attribute(0)]];
    float2 uv [[attribute(1)]];
    float4 tint [[attribute(2)]];
    float2 normalOct [[attribute(3)]];
};
struct WalkVertex {
    float4 clip [[position]];
    float3 world;
    float3 normal;
    float2 uv;
    float4 tint;
};
struct WalkFrame {
    float4x4 projection;
    float4 eyeTime;
    float4 sun;
    float4 anchor;
};
struct WalkMaterial {
    float4 color;
    float4 response; // roughness, saturation, foliage response, V2 surface
    uint4 maps;
};
struct WalkShadow {
    float4x4 projection;
    float strength;
    float bias;
    float2 texel;
};

static float3 walkNormal(float2 oct) {
    float3 n = float3(oct, 1 - abs(oct.x) - abs(oct.y));
    float edge = saturate(-n.z);
    n.xy += select(float2(edge), float2(-edge), n.xy >= 0);
    return normalize(n);
}

vertex float4 walkSunDepth(WalkPoint v [[stage_in]], constant float4x4& sun [[buffer(1)]],
                          device const float4x4* models [[buffer(2)]], uint id [[instance_id]]) {
    return sun * models[id] * float4(v.position, 1);
}

struct ShadowLeaf { float4 clip [[position]]; float2 uv; };
vertex ShadowLeaf walkFoliageSunVertex(WalkPoint v [[stage_in]], constant float4x4& sun [[buffer(1)]],
                                      device const float4x4* models [[buffer(2)]], uint id [[instance_id]]) {
    return {sun * models[id] * float4(v.position,1), v.uv};
}
fragment void walkFoliageSunFragment(ShadowLeaf v [[stage_in]], texture2d<float> albedo [[texture(0)]], sampler s [[sampler(0)]]) {
    if (albedo.sample(s,v.uv).a < .24) discard_fragment();
}

vertex WalkVertex walkSurfaceVertex(WalkPoint v [[stage_in]], constant WalkFrame& f [[buffer(1)]],
                                    device const float4x4* models [[buffer(2)]],
                                    constant WalkMaterial& mat [[buffer(3)]], uint id [[instance_id]]) {
    float4x4 m = models[id];
    float3 p = (m * float4(v.position, 1)).xyz + f.anchor.xyz;
    float3 a = m[0].xyz, b = m[1].xyz, c = m[2].xyz;
    float3x3 normals(cross(b,c), cross(c,a), cross(a,b));
    float3 n = normalize(normals * walkNormal(v.normalOct));
    if (mat.response.z > 0) {
        float wind = sin(f.eyeTime.w * 1.26 + p.z * .82 + p.x * .44) + .37 * sin(f.eyeTime.w * 2.07 + p.y * 2.3);
        p.xz += float2(.028, -.044) * wind * mat.response.z;
    }
    return {f.projection * float4(p,1), p, n, v.uv, v.tint};
}

static float daylightVisible(float3 p, constant WalkShadow& s, depth2d<float> map) {
    if (s.strength <= 0) return 1;
    float3 q = (s.projection * float4(p,1)).xyz;
    float2 uv = float2(.5 + .5*q.x, .5 - .5*q.y);
    if (any(uv <= 0) || any(uv >= 1) || q.z <= 0 || q.z >= 1) return 1;
    constexpr sampler pc(address::clamp_to_edge, filter::linear, compare_func::less_equal);
    float sum = 0;
    for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++)
            sum += map.sample_compare(pc, uv + float2(x,y) * s.texel, q.z - s.bias);
    return mix(1.0, sum / 9, s.strength);
}

static float2 dawnUV(float3 direction) {
    float azimuth = atan2(direction.z, direction.x);
    return float2(fract(azimuth * .15915494 + .45), acos(clamp(direction.y,-1.0,1.0)) * .31830989);
}

static float3 walkDisplay(float3 lit) {
    lit = max(lit, 0.0);
    return pow(lit/(1 + .36*lit), float3(1.0/2.2));
}

fragment float4 walkSurfaceFragment(WalkVertex v [[stage_in]], constant WalkFrame& f [[buffer(0)]],
    constant WalkMaterial& mat [[buffer(1)]], constant WalkShadow& terrain [[buffer(2)]],
    constant WalkShadow& traveller [[buffer(3)]], constant WalkShadow& dummy [[buffer(4)]], texture2d<float> albedo [[texture(0)]],
    texture2d<float> surface [[texture(1)]], depth2d<float> staticDepth [[texture(2)]],
    depth2d<float> movingDepth [[texture(3)]], texture2d<float> sky [[texture(4)]], depth2d<float> dummyDepth [[texture(5)]], sampler tiles [[sampler(0)]], constant SwordLamps& lamps [[buffer(7)]]) {
    float3 V = normalize(f.eyeTime.xyz-v.world);
    float3 dx = dfdx(v.world), dy = dfdy(v.world);
    float3 base = mat.color.rgb;
    if (mat.maps.x != 0) {
        float4 sample = albedo.sample(tiles, v.uv);
        if (mat.maps.z != 0 && sample.a < .24) discard_fragment();
        float3 photo = sample.rgb;
        base *= mix(float3(dot(photo,float3(.2126,.7152,.0722))),photo,mat.response.y);
    }
    float3 n = normalize(v.normal);
    if (mat.response.w > .5) { base = mix(base, v.tint.rgb, saturate(v.tint.a)); }
    else { n = normalize(cross(dy,dx)); base *= mix(float3(1),v.tint.rgb,.2); }
    n = faceforward(n, -V, n);
    float rough = mat.response.x;
    if (mat.maps.y != 0) {
        float3 data = surface.sample(tiles,v.uv).rgb;
        float2 du = dfdx(v.uv), dv = dfdy(v.uv);
        float3 k1 = cross(dy,n), k2 = cross(n,dx);
        float3 t = k1 * du.x + k2 * dv.x, b = k1 * du.y + k2 * dv.y;
        float frameSize = max(dot(t,t),dot(b,b));
        if (frameSize > 1.e-14) {
            float2 xy = (data.rg * 2 - 1) * .72;
            n = normalize(n * sqrt(max(.04,1-dot(xy,xy))) + (t*xy.x+b*xy.y)*rsqrt(frameSize));
        }
        rough = data.b;
    }
    float3 L = f.sun.xyz;
    float skyWeight = saturate(n.y * .48 + .52);
    float3 hemi = mix(float3(.25,.215,.17),float3(.66,.76,.87),skyWeight);
    float visible = daylightVisible(v.world + n*.018,terrain,staticDepth) * daylightVisible(v.world+n*.0015,traveller,movingDepth);
    visible *= daylightVisible(v.world + n*.004, dummy, dummyDepth);
    float nl = saturate(dot(n,L));
    float3 light = hemi + visible*nl*float3(2.1,1.70,1.28) + swordIncident(v.world,n,lamps);
    if (mat.maps.z != 0) light += visible * saturate(dot(-n,L)) * float3(.42,.55,.28);
    float3 h = normalize(L+V);
    float a2 = pow(clamp(rough,.12,.97),4);
    float denom = pow(max(.002,1 + (a2-1)*pow(saturate(dot(h,n)),2)),2);
    float gloss = min(3.0, a2/(3.14159 * denom)) * nl;
    float3 reflection = reflect(-V,n);
    constexpr sampler panorama(s_address::repeat,t_address::clamp_to_edge,filter::linear,mip_filter::linear);
    float fresnel = .035 + .45*pow(1-saturate(dot(n,V)),5);
    float3 reflected = sky.sample(panorama,dawnUV(reflection),level(rough*6)).rgb;
    return float4(walkDisplay(base*light + visible*gloss*float3(.085,.072,.058)
                             + reflected*fresnel*(1-rough)*(1-rough)),mat.color.a);
}

struct DawnRay { float4 clip [[position]]; float2 ndc; };
vertex DawnRay walkSkyVertex(uint id [[vertex_id]]) {
    const float2 p[] = {float2(-1,-1),float2(3,-1),float2(-1,3)};
    return {float4(p[id],1,1),p[id]};
}
fragment float4 walkSkyFragment(DawnRay ray [[stage_in]], constant float4x4& inverseProjection [[buffer(0)]],
                                constant float4& eye [[buffer(1)]], texture2d<float> sky [[texture(0)]]) {
    float4 point = inverseProjection * float4(ray.ndc,1,1);
    float3 direction = normalize(point.xyz / point.w - eye.xyz);
    constexpr sampler panorama(s_address::repeat,t_address::clamp_to_edge,filter::linear);
    // Retain only the authored sky above the local terrain; soften the bottom against the air.
    float3 d = normalize(float3(direction.x,max(.023,direction.y),direction.z));
    float3 rgb = sky.sample(panorama,dawnUV(d)).rgb;
    float horizon = 1 - smoothstep(-.04,.13,direction.y);
    rgb = mix(rgb,float3(.54,.605,.64),horizon*.70);
    return float4(pow(max(rgb,0.0),float3(1.0/2.2)),1);
}
