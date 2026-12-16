#include <metal_stdlib>
#include "SwordLighting.metalh"
#include "Daylight.metalh"
using namespace metal;

struct WalkPoint {
    float3 position [[attribute(0)]];
    float2 uv [[attribute(1)]];
    float4 tint [[attribute(2)]];
    float2 normalOct [[attribute(3)]];
    float ambientOcclusion [[attribute(4)]];
};
struct WalkVertex {
    float4 clip [[position]];
    float3 world;
    float3 normal;
    float2 uv;
    float4 tint;
    float ambientOcclusion;
};
struct WalkFrame {
    float4x4 projection;
    float4 eyeTime;
    float4 sun;
    float4 anchor;
};
enum class WalkSurface : uint { solid, albedo, water, cornea, silt };
struct WalkMaterial {
    float4 color;
    float4 response; // roughness, saturation, foliage response, vertex version minus one
    uint4 maps; // WalkSurface, relief, leaf coverage, valley atmosphere
    float4 glance; // world-space neck, yaw in radians
    float4 lids; // world-space eye hinge, closure fraction (-1 on other surfaces)
};
struct WalkShadow {
    float4x4 projection;
    float strength;
    float bias;
    float2 texel;
};
struct FootShadows {
    float4 left;
    float4 right;
    float4 forward;
    float4 drape;
};

static float underShoe(float3 surface, float4 sole, float2 forward) {
    float3 offset = surface - sole.xyz;
    float2 uv = float2(dot(offset.xz, forward), dot(offset.xz, forward.yx * float2(1,-1)));
    uv /= float2(.213, .124);
    float contact = 1 - smoothstep(.035, 1.0, dot(uv, uv));
    return sole.w * contact * (1 - smoothstep(.015, .046, abs(offset.y)));
}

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

static float3 rotateOnHinge(float3 v, float3 axis, float angle) {
    float c = cos(angle);
    return v * c + cross(axis, v) * sin(angle) + axis * dot(axis, v) * (1 - c);
}

vertex WalkVertex walkSurfaceVertex(WalkPoint v [[stage_in]], constant WalkFrame& f [[buffer(1)]],
                                    device const float4x4* models [[buffer(2)]],
                                    constant WalkMaterial& mat [[buffer(3)]], uint id [[instance_id]]) {
    float4x4 m = models[id];
    float3 p = (m * float4(v.position, 1)).xyz + f.anchor.xyz;
    float3 a = m[0].xyz, b = m[1].xyz, c = m[2].xyz;
    float3x3 normals(cross(b,c), cross(c,a), cross(a,b));
    float3 n = normalize(normals * walkNormal(v.normalOct));
    float4 tint = v.tint;
    float occlusion = mat.response.w > 1.5 ? v.ambientOcclusion : 0.0;
    if (mat.lids.w >= 0) {
        // Only the untextured lid batch uses the UV pair for sweep and rest yaw.
        // Rotate before the head turns so the hinge stays aligned to both eyes.
        float3 axis = float3(cos(v.uv.y), 0, -sin(v.uv.y));
        float sweep = v.uv.x * mat.lids.w;
        p = mat.lids.xyz + rotateOnHinge(p - mat.lids.xyz, axis, sweep);
        n = rotateOnHinge(n, axis, sweep);
        // Skin that was hidden behind the rim now receives light.
        occlusion = mix(occlusion, tint.a, mat.lids.w);
        tint.a = 1;
    }
    if (mat.glance.w != 0) {
        // Blend the turn inside the standing collar. The rest of the head is rigid.
        float angle = mat.glance.w * smoothstep(-.006, .052, p.y - mat.glance.y);
        float c = cos(angle), s = sin(angle);
        float2x2 yaw(float2(c, -s), float2(s, c));
        p.xz = mat.glance.xz + yaw * (p.xz - mat.glance.xz);
        n.xz = yaw * n.xz;
    }
    if (mat.response.z > 0) {
        float wind = sin(f.eyeTime.w * 1.26 + p.z * .82 + p.x * .44) + .37 * sin(f.eyeTime.w * 2.07 + p.y * 2.3);
        if (mat.response.w > 1.5) {
            // Version 3 foliage stores attachment to the stem in pigment alpha.
            // Roots and litter are pinned, while the flexible tips follow the breeze.
            wind *= (1 - tint.a) * smoothstep(0., .45, f.eyeTime.w);
            tint.a = 0;
        }
        p.xz += float2(.028, -.044) * wind * mat.response.z;
    }
    return {f.projection * float4(p,1), p, n, v.uv, tint, occlusion};
}

static float daylightVisible(float3 p, constant WalkShadow& s, depth2d<float> map, bool casterOnly = false) {
    if (s.strength <= 0) return 1;
    float3 q = (s.projection * float4(p,1)).xyz;
    float2 uv = float2(.5 + .5*q.x, .5 - .5*q.y);
    if (any(uv <= 0) || any(uv >= 1) || q.z <= 0 || (!casterOnly && q.z >= 1)) return 1;
    // The moving map encloses the character. A low sun can put the receiving
    // road well behind its far plane. Clamp the comparison to the clear depth
    // so a texel with no caster still passes the less-equal test.
    float reference = min(q.z - s.bias, 1.0);
    constexpr sampler pc(address::clamp_to_edge, filter::linear, compare_func::less_equal);
    float sum = 0;
    for (int y = -1; y <= 1; y++)
        for (int x = -1; x <= 1; x++)
            sum += map.sample_compare(pc, uv + float2(x,y) * s.texel, reference);
    return mix(1.0, sum / 9, s.strength);
}

// A broad bounce from the sunlit lane below the eaves. The lowered eyes see
// the street more than the sky.
static float3 cornealLight(float3 ray, float3 sky) {
    float3 street = normalize(float3(copysign(.756, ray.x), -.268, .806));
    float gleam = cornealGleam(ray, street, .018);
    return sky * (.041 * smoothstep(-.1, .45, ray.y)) + float3(.484, .458, .42) * gleam;
}

// Four jars and four roadside hollows. Each triangle carries a fixed tile
// centre. The 200-degree equidistant capture includes a gutter at the horizon.
static float3 waterReflection(texture2d<float> atlas, float2 centre, float3 ray) {
    constexpr sampler pool(address::clamp_to_edge, filter::linear, mip_filter::linear);
    float2 direction = float2(ray.x, -ray.z) / max(length(ray.xz), .00001);
    constexpr float fieldOfView = 200.0f * M_PI_F / 180.0f;
    float radius = acos(saturate(ray.y)) / fieldOfView;
    float2 uv = centre + direction * radius * float2(.25, .5);
    float footprint = max(length(dfdx(ray)), length(dfdy(ray))) * 74.;
    // Larger mips would average reflections from adjacent water surfaces.
    float3 signal = atlas.sample(pool, uv, level(clamp(log2(max(footprint, 1.)), .64, 3.))).rgb;
    // Undo the probe's daylight roll-off before mixing with reflected energy.
    // Bound the gain near the clipped sun to avoid amplifying 8-bit steps.
    return signal / max(1.0 - signal, float3(.19));
}

static float3 rippleNormal(float2 p, float time) {
    // Small capillary waves in world metres. The surface becomes still at time zero.
    float a = sin(dot(p, float2(49., 33.)) + 1.93 * time);
    float b = sin(dot(p, float2(-21., 93.)) - 2.31 * time);
    float c = cos(dot(p, float2(137., 23.)) + 3.04 * time);
    return normalize(float3(.014*a - .006*b + .008*c, 1., .01*a + .023*b + .002*c));
}

static float3 walkDisplay(float3 lit) {
    lit = max(lit, 0.0);
    return pow(lit/(1 + .36*lit), float3(1.0/2.2));
}

// The terraces are hundreds of metres behind the houses. Treat the light in the
// lower valley as humid air, with a shorter clear path at the bottom of the hill.
static float3 earlyMorning(float3 radiance, float3 world, float3 eye) {
    float metres = max(distance(eye, world) - 6.0, 0.0);
    float humidity = 1.0 - smoothstep(3.0, 41.0, world.y);
    float density = mix(.0044, .0095, humidity);
    float transmission = exp(-metres * density);
    float3 dawn = mix(float3(.46, .535, .628), float3(.383, .447, .494), humidity);
    float3 local = pow(max(radiance, 0.0), float3(1.075)) * float3(1.115,1.108,1.11);
    return mix(dawn, local, transmission);
}

// The exported slopes are already in metres along each chart axis. Recover
// the two *directions* separately so a long, narrow tile keeps both slopes.
// Screen Y points down. The two cofactors include the signed area, even
// when the chart is mirrored or the normal faces the back of the triangle.
static float3 walkReliefNormal(float3 n, float3 dx, float3 dy, float2 uvDx, float2 uvDy, float2 xy) {
    float3 rowX = cross(dy, n), rowY = cross(n, dx);
    float area = dot(dx, rowX);
    float3 u = rowX * uvDx.x + rowY * uvDy.x;
    float3 v = rowX * uvDx.y + rowY * uvDy.y;
    float2 axes = float2(dot(u, u), dot(v, v));
    // A missing or collapsed chart has no frame. An absolute area cutoff
    // would also discard real relief as the camera approaches the surface.
    if (area == 0 || min(axes.x, axes.y) <= 0 || uvDx.x * uvDy.y == uvDx.y * uvDy.x) return n;
    float2 slope = xy * rsqrt(axes) * sign(area);
    return normalize(n * sqrt(max(.04, 1 - dot(xy, xy))) + u * slope.x + v * slope.y);
}

fragment float4 walkSurfaceFragment(WalkVertex v [[stage_in]], constant WalkFrame& f [[buffer(0)]],
    constant WalkMaterial& mat [[buffer(1)]], constant WalkShadow& terrain [[buffer(2)]],
    constant FootShadows& feet [[buffer(6)]],
    constant WalkShadow& traveller [[buffer(3)]], constant WalkShadow& dummy [[buffer(4)]], texture2d<float> albedo [[texture(0)]],
    texture2d<float> surface [[texture(1)]], depth2d<float> staticDepth [[texture(2)]],
    depth2d<float> movingDepth [[texture(3)]], texture2d<float> sky [[texture(4)]], depth2d<float> dummyDepth [[texture(5)]], sampler tiles [[sampler(0)]], constant SwordLamps& lamps [[buffer(7)]]) {
    float3 V = normalize(f.eyeTime.xyz-v.world);
    float3 dx = dfdx(v.world), dy = dfdy(v.world);
    float2 uvDx = dfdx(v.uv), uvDy = dfdy(v.uv);
    float3 base = mat.color.rgb;
    WalkSurface finish = WalkSurface(mat.maps.x);
    if (finish == WalkSurface::albedo || finish == WalkSurface::silt) {
        float4 sample = albedo.sample(tiles, v.uv);
        if (mat.maps.z != 0 && sample.a < .24) discard_fragment();
        float3 photo = sample.rgb;
        base *= mix(float3(dot(photo,float3(.2126,.7152,.0722))),photo,mat.response.y);
    }
    float3 n = normalize(v.normal);
    if (mat.response.w > .5) { base = mix(base, v.tint.rgb, saturate(v.tint.a)); }
    else { n = normalize(cross(dy,dx)); base *= mix(float3(1),v.tint.rgb,.2); }
    n = faceforward(n, -V, n);
    bool water = finish == WalkSurface::water && n.y > .9;
    if (water) n = rippleNormal(v.world.xz, f.eyeTime.w);
    float rough = mat.response.x;
    if (mat.maps.y != 0) {
        float3 data = surface.sample(tiles, v.uv, gradient2d(uvDx, uvDy)).rgb;
        // Sediment covers the old relief and gloss as well as the colour.
        // Other painted surfaces such as dyed cloth retain their weave.
        float exposure = finish == WalkSurface::silt ? 1 - saturate(v.tint.a) : 1;
        float2 slope = (data.rg * 2 - 1) * (.72 * exposure);
        n = walkReliefNormal(n, dx, dy, uvDx, uvDy, slope);
        rough = mix(rough, data.b, exposure);
    }
    float3 L = f.sun.xyz;
    float skyWeight = saturate(n.y * .48 + .52);
    float3 hemi = mix(float3(.25,.215,.17),float3(.66,.76,.87),skyWeight);
    hemi *= 1 - .93 * v.ambientOcclusion;
    float visible = daylightVisible(v.world + n*.018, terrain, staticDepth);
    visible *= daylightVisible(v.world + n*.0015, traveller, movingDepth, true);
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
    float grazing = pow(1-saturate(dot(n,V)),5);
    float3 radiance;
    if (water) {
        float fresnel = .0204 + .9796 * grazing; // air against water, n = 1.333
        float3 reflected = waterReflection(albedo, v.uv, reflection);
        radiance = mix(base * light, reflected, fresnel) + visible * gloss * float3(.072,.062,.038);
    } else {
        float fresnel = .035 + .45 * grazing;
        float3 reflected = sky.sample(panorama,dawnUV(reflection),level(rough*6)).rgb;
        radiance = base * light + visible * gloss * float3(.085,.072,.058)
                 + reflected * fresnel * (1 - rough) * (1 - rough);
        if (finish == WalkSurface::cornea) radiance += cornealLight(reflection, reflected);
    }
    if (feet.drape.w > 0 && n.y > .3 && abs(v.world.y - feet.drape.y) < .075) {
        float left = underShoe(v.world, feet.left, feet.forward.xz);
        float right = underShoe(v.world, feet.right, feet.forward.xz);
        // The low hem screens diffuse skylight even in the shade of a roof.
        float3 offset = v.world - feet.drape.xyz;
        float2 axes = float2(dot(offset.xz, feet.forward.xz), dot(offset.xz, feet.forward.zx * float2(1,-1)));
        float2 distance = axes / float2(.53, .36);
        float skirt = feet.drape.w * exp(-dot(distance, distance) * 1.38) * (1 - smoothstep(.033, .075, abs(offset.y)));
        radiance *= (1 - left) * (1 - right) * (1 - skirt);
    }
    if (mat.maps.w != 0) radiance = earlyMorning(radiance, v.world, f.eyeTime.xyz);
    return float4(walkDisplay(radiance), mat.color.a);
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
