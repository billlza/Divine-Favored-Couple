#include <metal_stdlib>
#include "SwordLighting.metalh"
#include "Daylight.metalh"
#include "JourneyLighting.metalh"
#include "JourneyWeather.metalh"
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
    float contour [[clip_distance]];
};
struct WalkFrame {
    float4x4 projection;
    float4 eyeTime;
    float4 sun;
    float4 anchor;
    float4 springImpact;
    JourneyLight region;
    float4 escort, escortGround;
    float4 primary, secondary, tertiary; // first vertex, count, two shape weights
    uint4 morphBases; // immutable point offsets for the three active ranges
    float4 backGround;
    float4 water; // level, border scale, unused, -1 capture / 1 sample
    uint soleCount;
};
enum class WalkAtmosphere : uint { open, valley, court, regional };
enum class WalkSurface : uint { solid, albedo, water, cornea, silt, hillside, plaster, cliff, pine, fall, pool };
struct WalkMaterial {
    float4 color;
    float4 response; // roughness, saturation, foliage response, vertex version minus one
    uint4 maps; // WalkSurface, relief, leaf coverage, WalkAtmosphere
    float4 glance; // world-space neck, yaw in radians
    float4 lids; // world-space eye hinge, closure fraction (-1 on other surfaces)
    float4 emission; // linear RGB, JourneySurface ID
};
struct WalkShadow {
    float4x4 projection;
    float strength;
    float bias;
    float2 texel;
};
struct ChapterSole { float4 sole, axis; };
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

inline void journeyActorPose(thread float3& p, thread float3& n, constant WalkFrame& f) {
    if (f.anchor.w > .5) {
        float stride = sin(f.escort.z*6.2831853)*f.escort.w;
        float side = smoothstep(-.035,.035,p.x + (f.anchor.w < 1.5 ? .676 : 0.))*2.-1.;
        float step = side*stride;
        float foot = 1.-smoothstep(.07,.84,p.y);
        float sleeve = smoothstep(.72,1.05,p.y)*(1.-smoothstep(1.05,1.44,p.y));
        p.z += .217*step*foot - .063*stride*sleeve;
        p.y += .051*foot*max(0.,side*cos(6.2831853*f.escort.z))*f.escort.w;
        p.y += .018*(1.-foot)*step*step;
        float2x2 yaw=float2x2(float2(f.escort.x,f.escort.y),float2(-f.escort.y,f.escort.x));
        p.xz = yaw*p.xz;
        n.xz = yaw*n.xz;
    }
    p += f.anchor.xyz;
}

inline float armContour(float2 uv, float coverage) {
    return coverage - uv.x;
}

// Clip the forming figure and its actual shadow against exactly the same
// irregular edge. The other actors have a positive distance at every vertex.
inline float walkContour(float3 p, float2 field, constant WalkFrame& f) {
    if (f.anchor.w < -2.5) return armContour(field, f.escort.w);
    if (f.anchor.w < -1.5) {
        // Evaluate a stable world-space fade for both shadow and view.
        return f.escort.w - journeyHash(p.xz*23.31 + p.y*31.17);
    }
    return f.anchor.w < -.5 ? journeyBloom(p,f.escort) : 1.;
}
struct WalkMorphPoint {
    float4 firstOffset, firstNormal;
    float4 secondOffset, secondNormal;
};

// In both passes apply the folds before the joint. The range is global
// across the indexed draws so a UV seam can keep distinct target normals.
inline void applyMorph(thread float3& p, thread float3& n, constant WalkFrame& frame,
                        device const WalkMorphPoint* points, uint vertexID) {
    // A range can select a different speaker over time. Address the
    // immutable target array explicitly in both depth and colour passes.
    float4 morph = frame.primary;
    uint base = frame.morphBases.x;
    uint index = vertexID - uint(morph.x);
    if (index >= uint(morph.y)) {
        morph = frame.secondary;
        base = frame.morphBases.y;
        index = vertexID - uint(morph.x);
        if (index >= uint(morph.y)) {
            morph = frame.tertiary;
            base = frame.morphBases.z;
            index = vertexID - uint(morph.x);
            if (index >= uint(morph.y)) return;
        }
    }
    index += base;
    device const WalkMorphPoint& key = points[index];
    p += key.firstOffset.xyz * morph.z + key.secondOffset.xyz * morph.w;
    n += (key.firstNormal.xyz - n) * morph.z + (key.secondNormal.xyz - n) * morph.w;
}

struct ActorDepth { float4 clip [[position]]; float contour [[clip_distance]]; };
vertex ActorDepth walkActorDepth(WalkPoint v [[stage_in]], constant WalkFrame& f [[buffer(1)]],
                             device const float4x4* models [[buffer(2)]], uint id [[instance_id]],
                             device const WalkMorphPoint* points [[buffer(4)]], uint index [[vertex_id]]) {
    float3 p = v.position, n = float3(0,1,0);
    applyMorph(p, n, f, points, index);
    p = (models[id]*float4(p,1)).xyz;
    journeyActorPose(p,n,f);
    return {f.projection*float4(p,1),walkContour(p,v.tint.xy,f)};
}

// Fine hair keeps its authored three-dimensional spine, with the two
// vertices of each section sharing a frame. Widen the raster footprint,
// never the optical radius. The fragment integrates only the real strand.
vertex WalkVertex walkFilamentVertex(WalkPoint v [[stage_in]], constant WalkFrame& f [[buffer(1)]],
                                    device const float4x4* models [[buffer(2)]], uint id [[instance_id]]) {
    float4x4 m = models[id];
    float3 across = walkNormal(v.normalOct);
    float3 center = (m * float4(v.position - v.uv.x * across, 1.)).xyz + f.anchor.xyz;
    float3 tangent = normalize((m * float4(v.tint.rgb * 2. - 1., 0.)).xyz);
    float3 sight = f.eyeTime.xyz - center;
    float3 side = cross(tangent, sight);
    float3 axis = dot(side,side) > 1e-12 ? normalize(side) : normalize((m * float4(across,0.)).xyz);
    float3 n = normalize(cross(axis,tangent));
    float3 focal = float3(f.projection[0].y, f.projection[1].y, f.projection[2].y);
    float depth = (f.projection * float4(center,1.)).w;
    float radius = abs(v.uv.x);
    // Guard band for one pixel of filter support down to a 512-line view.
    float reach = radius + max(depth, 0.) / (512. * max(length(focal), .001));
    float offset = copysign(reach, v.uv.x);
    float3 p = center + axis * offset;
    return {f.projection * float4(p,1.), center, n, float2(offset,radius),
            float4(0.,0.,0.,v.tint.a), v.ambientOcclusion, walkContour(center,v.tint.xy,f)};
}

inline float hairCoverage(float2 metric, float dx, float dy) {
    float footprint = max(1e-8, length(float2(dx,dy)));
    float center = .5 - abs(metric.x) / footprint;
    float halfWidth = metric.y / footprint;
    return saturate(center + halfWidth) - saturate(center - halfWidth);
}

vertex WalkVertex walkSurfaceVertex(WalkPoint v [[stage_in]], constant WalkFrame& f [[buffer(1)]],
                                    device const float4x4* models [[buffer(2)]],
                                    constant WalkMaterial& mat [[buffer(3)]], uint id [[instance_id]],
                                    device const WalkMorphPoint* points [[buffer(4)]], uint index [[vertex_id]]) {
    float4x4 m = models[id];
    float3 p = v.position, n = walkNormal(v.normalOct);
    applyMorph(p, n, f, points, index);
    p = (m * float4(p, 1)).xyz;
    float3 a = m[0].xyz, b = m[1].xyz, c = m[2].xyz;
    float3x3 normals(cross(b,c), cross(c,a), cross(a,b));
    n = normalize(normals * n);
    journeyActorPose(p,n,f);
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
        // Rotate the breeze without exceeding the swept radius used
        // for path clearance. The root weight still pins each stem.
        float2 drift = float2(.028, -.044);
        if (f.region.windFront.w > 0.) {
            drift = mix(drift, f.region.windFront.xy * length(drift), traceShade(p, f.region));
        }
        p.xz += drift * wind * mat.response.z * (1. - f.region.stillAir);
    }
    if (mat.emission.w > 0.) {
        JourneySurface kind = JourneySurface(uint(mat.emission.w));
        float2 motion = kind == JourneySurface::riteCrack ? ruptureCentre(tint.xy, f.region.event) : v.uv;
        p = journeyMotion(kind, p, motion, f.eyeTime.w, f.region.event, f.region.stillAir);
        if (kind == JourneySurface::roofFan && f.region.stillAir < .5) n.xz = fanTurn(n.xz, f.eyeTime.w);
        passageMotion(kind, p, n, v.uv, f.eyeTime.w, f.region);
    }
    float contour = walkContour(p,v.tint.xy,f);
    if (f.water.w < 0.) {
        // Preserve signed distances across large bank triangles.
        float level = p.y - f.water.x;
        contour = f.anchor.w < -.5 ? min(contour, level) : level;
    }
    if (mat.emission.w == float(JourneySurface::ascentRay)) {
        // The water plane and the advancing tip can both cut a shaft.
        // Keep the more restrictive distance in the reflection pass.
        contour = min(contour, columnDistance(v.uv, f.region.event.w));
    }
    return {f.projection * float4(p,1), p, n, v.uv, tint, occlusion, contour};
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

// Orthographic sunlight. In a wide valley adjacent shadow texels can
// differ in depth by more than the receiver bias even on level ground.
// Reconstruct the receiver plane from the triangle, never the relief map.
// Four gathers cover the sixteen texels of a bilinear 3x3 PCF kernel.
static float terrainVisibility(float3 p, float3 dx, float3 dy,
                               constant WalkShadow& s, depth2d<float> map) {
    if (s.strength <= 0.) return 1.;
    float3 q = (s.projection * float4(p, 1.)).xyz;
    float2 uv = .5 + float2(.5, -.5) * q.xy;
    if (any(uv <= 0.) || any(uv >= 1.) || q.z <= 0. || q.z >= 1.) return 1.;

    float3 a = (s.projection * float4(dx, 0.)).xyz;
    float3 b = (s.projection * float4(dy, 0.)).xyz;
    float3 plane = cross(a, b);
    // A light-parallel face has no well-defined depth gradient. Bound
    // extrapolation near grazing angles and leave collapsed faces flat.
    float limit = max(1.e-24, .063 * length(plane.xy));
    float2 slope = -plane.xy / copysign(max(abs(plane.z), limit), plane.z);
    slope *= float2(2., -2.) * s.texel;

    float2 texel = uv / s.texel - .5;
    float2 base = floor(texel);
    float2 fraction = texel - base;
    float2 last = float2(map.get_width(), map.get_height()) - 1.;
    constexpr sampler fetch(address::clamp_to_edge, filter::nearest);
    float result = 0.;
    for (int y = 0; y < 2; ++y) {
        for (int x = 0; x < 2; ++x) {
            float2 origin = base + float2(2*x - 1, 2*y - 1);
            float4 depth = map.gather(fetch, (origin + 1.) * s.texel);
            // Gather order is lower left, lower right, upper right, upper left.
            float4 du = clamp(origin.x + float4(0,1,1,0), 0., last.x) - texel.x;
            float4 dv = clamp(origin.y + float4(1,1,0,0), 0., last.y) - texel.y;
            float4 test = min(1., q.z - s.bias + du*slope.x + dv*slope.y);
            float2 wx = x ? float2(1., fraction.x) : float2(1. - fraction.x, 1.);
            float2 wy = y ? float2(1., fraction.y) : float2(1. - fraction.y, 1.);
            result += dot(step(test, depth), wx.xyyx * wy.yyxx);
        }
    }
    return mix(1., result / 9., s.strength);
}

// Share a receiver between the two projections. Outside the transition
// band only one 3x3 PCF kernel is sampled. Keep away from the map edge so
// the clamp sampler cannot drag a cut-off silhouette along the border.
static float actorVisibility(float3 world, constant WalkShadow& wide, depth2d<float> base,
                             constant WalkShadow& detail, depth2d<float> nearMap) {
    if (detail.strength <= 0) return daylightVisible(world, wide, base);
    float2 uv = abs((detail.projection * float4(world, 1)).xy);
    float edge = max(uv.x, uv.y);
    if (edge >= .97) return daylightVisible(world, wide, base);
    float close = daylightVisible(world, detail, nearMap);
    if (edge <= .74) return close;
    return mix(close, daylightVisible(world, wide, base), smoothstep(.74, .97, edge));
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

// Average short crests where more than one would land on a pixel.
// Advect the fine capillaries separately from the broader current.
static float3 riverNormal(float2 p, float footprint, float t) {
    float2 q = p + float2(.321,-.034)*t;
    float curl = journeyNoise(q*1.83) - .5;
    float2 fine = q*float2(8.1,17.3)+float2(-.91,.77)*t;
    float crosswave = journeyNoise(fine+curl) - .5;
    float along = journeyNoise(float2(19.3,7.6)*q+float2(.37,.81)*t) - .5;
    float visible = 1. - smoothstep(.012,.12,footprint);
    float2 wave = float2(sin(11.27*q.x+4.32*q.y+curl*4.1),cos(5.74*q.x-14.41*q.y+curl*5.3));
    float2 slope = .014*wave*(1.-smoothstep(.1,.41,footprint)) + .053*float2(along,crosswave)*visible;
    return normalize(float3(slope.x,1,slope.y));
}

// Two crossing ripples concentrate light along curved lines on the
// shoal and on the scales. Project in world space so a fish passes
// through the pattern. Fade the fine term before it aliases.
static float3 pondLight(float3 p, float3 n, float time, float footprint, float3 incident) {
    float2 q = p.xz + float2(.32,-.21)*p.y;
    float phase = time*.831;
    float2 waves = float2(.19*sin(4.31*q.x+3.84*q.y+phase),
                          .23*cos(1.88*q.x-5.31*q.y-phase*.72));
    float2 flow = q + waves + .056*sin(q.yx*18.42+phase);
    float3 crest = float3(8.1*flow.x+5.4*flow.y, 7.7*flow.y-4.7*flow.x, 12.8*flow.y+10.4*flow.x);
    float3 pulse = cos(crest + phase*float3(.69,-1.21,1.33));
    float field = dot(pulse,float3(.78,.67,.35));
    float blur = saturate(footprint*13.);
    float net = exp(-abs(field)*mix(9.3,2.1,blur)) * (1. - blur);
    float canopy = .37 + .63 * journeyNoise(q*.893 + .033*time);
    float sun = canopy * (.21+.79*saturate(n.y));
    float3 filtered = incident * float3(.64,.91,1.013) + float3(.004,.024,.022);
    return filtered*(.92+.83*net*sun) + (.263*net*sun)*float3(.64,1.,.77);
}

static float3 reflectedRiver(float3 p, float3 v, float3 n, float3 base, float3 light,
                             float footprint, float specular, constant WalkFrame& f,
                             texture2d<float> reflection) {
    constexpr sampler stream(filter::linear, mip_filter::linear, address::clamp_to_edge);
    float4 clip = f.projection * float4(p,1);
    float2 uv = .5 + float2(.5,-.5) * f.water.y * clip.xy / max(clip.w,.001);
    float2 drift = float2(f.projection[0].x*n.x + f.projection[2].x*n.z,
                          -f.projection[1].y*(n.z*v.z+n.x*v.x));
    float distance = length(f.eyeTime.xyz-p);
    float scale = .126 + .11*saturate(distance*.12);
    uv += clamp(drift*scale, float2(-.046), float2(.046));
    float3 sample = reflection.sample(stream, uv, level(.37 + 1.81*smoothstep(.007,.114,footprint))).rgb;
    float3 linear = pow(max(sample,0.), float3(2.2));
    linear /= max(.08, 1.-.36*linear);
    float fresnel = .032 + .89*pow(1.-saturate(dot(v,n)),4.);
    float current = journeyNoise(p.xz*float2(.69,1.71)+f.eyeTime.w*float2(.17,.032));
    float3 bed = base*(.44+.67*current)*(.39+.61*light);
    return mix(bed,linear,fresnel) + float3(.074,.069,.05)*specular;
}

// A low mist pool hangs between the town and the summit. Integrate its density
// from both directions so the roofs emerge gradually when looking downhill.
static float lowMist(float height) {
    return 1.0 - smoothstep(1., 25., height);
}

// Interpolate independent patches across the fields without repeating
// the period of the underlying photograph.
static float fieldPatch(float2 p) {
    float2 cell = floor(p);
    float2 f = fract(p);
    f = f * f * (3. - 2. * f);
    float4 x = cell.x + float4(0,1,0,1);
    float4 y = cell.y + float4(0,0,1,1);
    float4 h = fract(.1031 * x + .11369 * y);
    h *= (h + 33.33) * (h + h);
    h = fract(h);
    return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}

// World-space slices keep the cloud bank on the slopes as the walker turns.
// Only the distant valley uses these samples. Still mode holds the drift at zero.
static float ridgeMist(float3 eye, float3 ray, float distance, float time) {
    if (distance <= 26.) return 0.;
    float3 direction = ray / distance;
    float sum = 0.;
    for (int i = 0; i < 4; ++i) {
        float depth = 38. + 36. * float(i);
        float3 p = eye + direction * depth;
        float2 drift = p.xz - float2(.52, -.16) * time;
        float cloud = fieldPatch(drift * float2(.032, .048));
        float fringe = fieldPatch(drift * .103 + cloud);
        float centre = 12. + 11. * cloud + 2.5 * fringe;
        float height = (p.y - centre) / (2.5 + 4.2 * cloud);
        float density = exp(-height * height) * smoothstep(.2, .82, cloud + .24 * (fringe - .5));
        sum += density * smoothstep(depth - 12., depth + 16., distance);
    }
    return 1. - exp(-.227 * sum);
}

// All shoreline effects use geometry in world metres. The spring's second
// coordinate is the flight time authored along each falling streamline.
static float3 fallingWater(float2 flow, float seconds, float3 sky, float sun) {
    float elapsed = flow.y - seconds;
    float path = flow.x + .045 * sin(12. * flow.x - elapsed * 8.);
    float strand = fieldPatch(float2(path * 7., elapsed * 4.5));
    float spray = fieldPatch(float2(path * 15., elapsed * 9.1));
    float film = fieldPatch(float2(flow.x * 2., elapsed * 1.3));
    float turbulence = smoothstep(.12, 1.46, flow.y);
    float foam = smoothstep(.19,.91, .38*strand + .33*spray + .29*film + .105*turbulence);
    float3 white = float3(.653,.778,.824) * (.58 + .24*sun + .26*spray);
    return mix(float3(.012,.051,.067) + .135 * sky, white, foam);
}

// Integrate the visible chord of a spray plume. The end of the segment
// is the actual opaque surface, so the terrace and near trunks occlude it.
static float impactSpray(float3 eye, float3 world, float3 impact, float time) {
    constexpr float3 scale = float3(.213, .32, .34);
    float3 origin = (eye - impact) * scale;
    float3 ray = (world - eye) * scale;
    float distance = length(ray);
    float3 direction = ray / max(distance, .0001);
    float mid = -dot(direction, origin);
    float3 closest = origin + mid * direction;
    float span2 = 1. - dot(closest, closest);
    if (span2 <= 0. || mid < -1. || mid > distance + 1.) return 0.;
    float halfSpan = sqrt(span2);
    float enter = max(mid - halfSpan, 0.);
    float exitDepth = min(mid + halfSpan, distance);
    if (exitDepth <= enter) return 0.;
    float3 p = (origin + .5 * (enter + exitDepth) * direction) / scale;
    float2 chart = p.xy + float2(.38, -.23) * p.z;
    float eddy = fieldPatch(chart * 1.24 - float2(.34, 1.58) * time);
    float spray = fieldPatch(chart * 3.2 + eddy - float2(.7, 2.74) * time);
    float density = (.23 + .64 * eddy + .42 * spray) * exp(-.59 * max(p.y, 0.));
    return 1. - exp(-density * span2 * (exitDepth - enter));
}

static float3 plungePool(float2 metres, float seconds, float3 reflected, float grazing) {
    float radius = length(metres * float2(.63,1.));
    float drift = fieldPatch(metres * 1.41 - float2(.15,.45) * seconds);
    float ripples = sin(11.*radius - 5.4*seconds + 4.*drift);
    float foam = 1. - smoothstep(.36,2.23,radius+.62*(drift-.5)+.16*ripples);
    float3 water = mix(float3(.018,.108,.099),float3(.088,.28,.239),drift);
    water = mix(water,reflected,.12+.43*grazing);
    water += float3(.22,.32,.35) * max(ripples,0.) * exp(-.44*radius);
    return mix(water,float3(.73,.84,.82)*(.47+.41*drift),foam);
}

// Relief follows the bedding plane, with a second oblique chart on the
// returns. Attenuate the fine fissures before they alias at the horizon.
static float rockDetail(float2 p, float footprint) {
    float wide = fieldPatch(p);
    float faces = fieldPatch(p*2.31 + .84*wide);
    float fine = fieldPatch(p*5.17 + float2(faces,wide)*1.32);
    float grit = fieldPatch(p*12.03 + float2(fine,faces)*1.93);
    return .44*wide + .28*faces + .18*mix(fine,.5,smoothstep(.092,.226,footprint))
         + .10*mix(grit,.5,smoothstep(.033,.097,footprint));
}

static float3 exposedCliff(float3 pos, thread float3& n, float3 dx, float3 dy) {
    float2 side = float2(pos.x + .73*pos.z, pos.y + .22*pos.x - .096*pos.z);
    float footprint = max(length(dx),length(dy));
    float bed = rockDetail(side * float2(.39,.11),footprint*.39);
    float2 fissures = side * float2(1.63,.46) + bed*1.79;
    float seams = rockDetail(fissures,footprint*1.63);
    float detail = rockDetail(float2(pos.z-.88*pos.x,side.y*1.7) + seams*1.36,footprint*1.7);
    float erosion = smoothstep(.26,.57,seams*.71 + detail*.29);
    float stain = fieldPatch(side * float2(2.55,.22) + bed);
    float moss = smoothstep(.42,.82, .61*max(0.,n.y) + .48*bed + .35*detail + .26*stain - .2);
    float3 slate = mix(float3(.018,.033,.043),float3(.192,.18,.151),smoothstep(.27,.72,bed));
    float3 surface = mix(slate*(.31+.66*erosion),float3(.036,.068,.033)*(.35+detail),moss);
    // Reconstruct the surface-space gradient in metres, keeping the sign
    // when looking at the opposite face of a shelf.
    float height = .23*bed + .113*seams + .048*detail;
    float3 a = cross(dy,n), b = cross(n,dx);
    float det = dot(dx,a);
    float3 gradient = (a*dfdx(height) + b*dfdy(height))*sign(det)/max(abs(det),1.e-7);
    n = normalize(n - gradient * (1.-smoothstep(.2,.77,footprint)));
    float shadow = mix(.41,.86,smoothstep(12.1,23.,pos.y));
    return surface * (.32+1.09*detail+.241*stain) * shadow;
}


static float3 plasterPatina(float3 base, float3 p) {
    float2 wall = float2(p.x + .83*p.z,p.y);
    float broad = fieldPatch(wall * float2(1.48,1.12));
    float stain = fieldPatch(wall * float2(13.6,1.57) + broad*.8);
    float dirt = fieldPatch(wall * float2(16.,22.));
    // The road falls from the entrance to the level at the granaries.
    float floorHeight = mix(-.43,-1.11,smoothstep(7.,34.,-p.z));
    float damp = 1.-smoothstep(.085,.66,p.y-floorHeight+.31*(stain-.5)+.17*(dirt-.5));
    float lime = smoothstep(.29,.67,broad*.64+stain*.22+dirt*.14);
    base *= .72 + .28*lime + .23*stain;
    return mix(base,base*float3(.36,.515,.365),damp*.91);
}


static float3 earlyMorning(float3 radiance, float3 world, float4 eyeTime, float3 sun) {
    float3 eye = eyeTime.xyz;
    float3 ray = world - eye;
    float metres = max(length(ray) - 6.0, 0.0);
    float humidity = (lowMist(eye.y) + 4. * lowMist(.5 * (eye.y + world.y)) + lowMist(world.y)) / 6.;
    // The renderer also integrates the distance haze in its depth pass.
    float transmission = exp(-metres * mix(.0019, .0054, humidity));
    float forward = saturate(dot(ray, sun) / max(.001, length(ray)));
    float3 dawn = mix(float3(.235, .356, .465), float3(.272, .364, .39), humidity);
    dawn += float3(.36, .223, .09) * pow(forward, 5.);
    float3 local = pow(max(radiance, 0.0), float3(1.075)) * float3(1.115,1.108,1.11);
    float bank = ridgeMist(eye, ray, length(ray), eyeTime.w);
    float3 mist = mix(float3(.519,.616,.7), float3(.94,.83,.69), pow(forward, 3.));
    return mix(mix(dawn, local, transmission), mist, bank);
}

struct CranePoint { float4 position; float4 colour; };
struct CraneVertex { float4 clip [[position]]; float3 world; float3 colour; };

// A formation on an elliptical path, banked into the turn. The shoulder
// rotates the whole wing. Only the outer panel trails the wrist on upstrokes.
vertex CraneVertex ridgeCraneVertex(uint id [[vertex_id]], uint bird [[instance_id]],
                                    device const CranePoint* mesh [[buffer(0)]],
                                    constant WalkFrame& f [[buffer(1)]]) {
    float t = f.eyeTime.w;
    float s = (t - 5.) * .167;
    float angle = s - (bird == 0 ? 0. : .11 * float(bird));
    float3 forward = normalize(float3(54. * cos(angle), 0., 34. * sin(angle)));
    float3 right = float3(-forward.z, 0., forward.x);
    float3 up = float3(0., 1., 0.);
    float phase = t * 9.2 + 1.92 * float(bird);
    float beat = smoothstep(-.45, .44, sin(.87 * t + float(bird)));
    float3 centre = float3(54. * sin(angle), 31. + 2.2 * sin(s), -130. - 34. * cos(angle));
    centre += right * (bird == 1 ? 4.4 : (bird == 2 ? -6.3 : 0.));
    centre.y += float(bird) * .55 - .046 * beat * sin(phase);
    float3 local = mesh[id].position.xyz;
    if (mesh[id].position.w > 0) {
        float span = abs(local.z) - .065;
        float inner = min(.675, span), tip = span - inner;
        float flap = .12 + .53 * beat * sin(phase);
        float bend = flap - .23 * beat * cos(phase);
        local.y += inner * sin(flap) + tip * sin(bend);
        local.z = sign(local.z) * (.065 + inner * cos(flap) + tip * cos(bend));
    }
    float bank = -.14 - .079 * sin(angle);
    float3 wing = right * cos(bank) + up * sin(bank);
    float3 normal = up * cos(bank) - right * sin(bank);
    float3 p = centre + local.x * forward + local.y * normal + local.z * wing;
    return {f.projection * float4(p, 1.), p, mesh[id].colour.rgb};
}

fragment float4 ridgeCraneFragment(CraneVertex v [[stage_in]], constant WalkFrame& f [[buffer(0)]]) {
    float3 axis = cross(dfdx(v.world), dfdy(v.world));
    float3 normal = axis * rsqrt(max(dot(axis, axis), 1.e-14));
    float light = .29 + .68 * saturate(dot(normal, f.sun.xyz));
    float3 colour = earlyMorning(v.colour * light, v.world, f.eyeTime, f.sun.xyz);
    return float4(walkDisplay(colour), 1.);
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

// Integrate the shadowed part of the light path. The sampled depth
// belongs to the real pines and roofs casting onto the court. Midpoints
// in the same sun-space segment follow the camera without temporal noise.
static float3 courtAir(float3 rgb, float3 eye, float3 world, float3 sun,
                       constant WalkShadow& terrain, depth2d<float> shadow) {
    float3 ray = world - eye;
    float metres = max(.001, length(ray));
    float3 direction = ray/metres;
    float reach = min(metres, 21.);
    float forward = pow(saturate(dot(direction,sun)), 3.);
    float shafts = 0.;
    constexpr sampler pcf(address::clamp_to_edge,filter::linear,compare_func::less_equal);
    constexpr int steps = 8;
    for (int i=0; i<steps; ++i) {
        float3 p = eye + direction * (reach*(float(i)+.5)/float(steps));
        float3 q = (terrain.projection * float4(p,1)).xyz;
        float2 uv = q.xy*float2(.5,-.5)+.5;
        if (all(uv > 0) && all(uv < 1) && q.z > 0 && q.z < 1) {
            float visible = shadow.sample_compare(pcf,uv,q.z-terrain.bias);
            shafts += visible * pineGap(p,sun);
        }
    }
    float fog = pineMist(eye,world);
    float3 mist = mix(float3(.099,.202,.253),float3(.51,.55,.57),smoothstep(9.,64.,metres));
    mist += float3(.41,.204,.066)*forward;
    float glow = (shafts/float(steps)) * (1.-exp(-reach*.048)) * (.034+.32*forward);
    return mix(rgb,mist,fog)+float3(1.,.68,.31)*glow;
}

fragment float4 walkSurfaceFragment(WalkVertex v [[stage_in]], constant WalkFrame& f [[buffer(0)]],
    constant WalkMaterial& mat [[buffer(1)]], constant WalkShadow& terrain [[buffer(2)]],
    constant WalkShadow& hills [[buffer(5)]], depth2d<float> hillDepth [[texture(6)]],
    constant FootShadows& feet [[buffer(6)]],
    constant ChapterSole* soles [[buffer(8)]],
    constant WalkShadow& actorDetail [[buffer(9)]], depth2d<float> detailDepth [[texture(7)]],
    constant WalkShadow& traveller [[buffer(3)]], constant WalkShadow& dummy [[buffer(4)]], texture2d<float> albedo [[texture(0)]],
    texture2d<float> surface [[texture(1)]], depth2d<float> staticDepth [[texture(2)]],
    depth2d<float> movingDepth [[texture(3)]], texture2d<float> sky [[texture(4)]], depth2d<float> dummyDepth [[texture(5)]], sampler tiles [[sampler(0)]], constant SwordLamps& lamps [[buffer(7)]]) {
    float3 V = normalize(f.eyeTime.xyz-v.world);
    float3 dx = dfdx(v.world), dy = dfdy(v.world);
    float2 uvDx = dfdx(v.uv), uvDy = dfdy(v.uv);
    float3 base = mat.color.rgb;
    WalkSurface finish = WalkSurface(mat.maps.x);
    // Settle the coverage mask after computing screen gradients, before
    // the shadow samples. A gap in the moving sheet exposes the rock
    // underneath and must not write either colour or depth.
    if (finish == WalkSurface::fall) {
        float flight = v.uv.y - f.eyeTime.w;
        float spread = smoothstep(.02, 1.48, v.uv.y);
        float fringe = fieldPatch(float2(v.uv.x * 8.1, flight * 10.));
        float split = fieldPatch(float2(v.uv.x * 12.4 + .82 * fringe, flight * 2.1));
        float thin = smoothstep(.47, .86, split) * spread;
        if (v.tint.r < .04 + .16 * fringe + .52 * thin) { discard_fragment(); return float4(0.); }
    }
    if (finish == WalkSurface::albedo || finish == WalkSurface::silt || finish == WalkSurface::hillside || finish == WalkSurface::plaster) {
        float4 sample = albedo.sample(tiles, v.uv);
        if (mat.maps.z != 0 && sample.a < .24) { discard_fragment(); return float4(0.); }
        float3 photo = sample.rgb;
        base *= mix(float3(dot(photo,float3(.2126,.7152,.0722))),photo,mat.response.y);
    }
    float3 n = normalize(v.normal);
    if (mat.emission.w == float(JourneySurface::fineHair)) {
        base *= mix(.81,1.21,v.tint.w);
    } else if (mat.response.w > .5) { base = mix(base, v.tint.rgb, saturate(v.tint.a)); }
    else { n = normalize(cross(dy,dx)); base *= mix(float3(1),v.tint.rgb,.2); }
    if (mat.emission.w == float(JourneySurface::silkVeil) && dot(n, V) <= 0.) { discard_fragment(); return float4(0.); }
    n = faceforward(n, -V, n);
    if (finish == WalkSurface::cliff) base = exposedCliff(v.world, n, dx, dy);
    if (finish == WalkSurface::plaster) base = plasterPatina(base, v.world);
    if (finish == WalkSurface::pine) {
        float variation = fieldPatch(v.world.xz * .37 + v.world.y * .28);
        float2 spray = v.world.xz * 3.2 + v.world.y*float2(4.7,1.6);
        float needles = fieldPatch(spray + 1.97*variation);
        base *= mix(float3(.66,.8,.77),float3(1.52,1.27,.96),variation)*(.32+1.2*needles);
    }
    if (finish == WalkSurface::hillside) {
        // Sample the same rock at two geological scales, on a slanted
        // projection following the exposed strata. Moss collects on ledges.
        float2 stone = float2(v.world.x + .49 * v.world.z, v.world.y + .21 * v.world.z - .13 * v.world.x);
        float2 ledges = stone * float2(.024, .089);
        float strata = albedo.sample(tiles, ledges).g;
        float flecks = albedo.sample(tiles, .107 * stone.yx).r;
        float outcrop = fieldPatch(stone * float2(.064,.14));
        float vein = fieldPatch(stone * float2(.21,.44) + outcrop * 1.63);
        float grass = smoothstep(.18,.76, n.y + .78 * (outcrop-.5) + .47 * (vein-.5));
        float3 slate = mix(float3(.086,.116,.127), float3(.23,.235,.228), saturate(2.7 * flecks));
        float3 bracken = mix(float3(.04,.086,.056), float3(.119,.165,.075), saturate(2.5 * strata));
        float relief = fieldPatch(stone * float2(.29,.13) + vein);
        float3 cover = mix(bracken*.65,bracken*float3(1.43,1.19,.81),relief);
        base = mix(base*.93, mix(slate * (.49+.73*relief), cover, grass), .64);
        base *= clamp(.33 + .68 * flecks + .61 * strata + .43 * vein + .16 * outcrop, .37, 1.30);
    }
    JourneySurface kind = JourneySurface(uint(mat.emission.w));
    if (kind == JourneySurface::medicineDregs) {
        float scorched = furnaceScorch(f.region.event.w);
        base *= mix(float3(1.), float3(.077,.061,.041), scorched);
    }
    if (kind == JourneySurface::mountain || kind == JourneySurface::alpine || kind == JourneySurface::basalt) {
        float3 colour = journeyRidge(kind, v.world, n, base);
        if (kind == JourneySurface::mountain) {
            // Continue the cliff material up the lower outcrops. As beds of
            // stone become smaller than a pixel, resolve them into the wider
            // strata. Erode the steep faces without darkening tree cover.
            float3 local = n;
            float3 veins = exposedCliff(v.world, local, dx, dy);
            float coverage = (1. - smoothstep(.12, .68, max(length(dx), length(dy)))) *
                             (1. - smoothstep(.39, .83, n.y));
            n = normalize(mix(n, local, .61 * coverage));
            colour = mix(colour, veins * float3(1.63,1.77,1.97), .73 * coverage);
        }
        base = colour;
    }
    float footprint = max(length(dx.xz), length(dy.xz));
    bool lake = kind == JourneySurface::lakeDepth;
    bool pool = kind == JourneySurface::shallowPond;
    bool stream = (kind == JourneySurface::water || lake || pool) && f.water.w > 0.;
    if (lake) {
        n = basinNormal(v.world.xz - f.region.event.xz, f.region.event.w, f.eyeTime.w, footprint);
    }
    if (kind == JourneySurface::water || pool) {
        n = stream ? riverNormal(v.world.xz, footprint, f.eyeTime.w) : rippleNormal(v.world.xz, f.eyeTime.w);
    }
    bool water = finish == WalkSurface::water && n.y > .9;
    if (water || finish == WalkSurface::pool) n = rippleNormal(v.world.xz, f.eyeTime.w);
    float rough = mat.response.x;
    if (mat.maps.y != 0) {
        float3 data = surface.sample(tiles, v.uv, gradient2d(uvDx, uvDy)).rgb;
        // Sediment covers the old relief and gloss as well as the colour.
        // Other painted surfaces such as dyed cloth retain their weave.
        float exposure = finish == WalkSurface::silt ? 1 - saturate(v.tint.a) : 1;
        float2 slope = (data.rg * 2 - 1) * (.72 * exposure);
        n = walkReliefNormal(n, dx, dy, uvDx, uvDy, slope);
        if (mat.maps.y == 1) rough = mix(rough, data.b, exposure);
    }
    float4 wear = float4(0.);
    if (kind == JourneySurface::forgedPlate) {
        wear = workedMetal(v.uv, max(length(uvDx),length(uvDy)));
        rough = clamp(rough + .119*wear.y - .073*wear.x - .053*wear.w, .193, .69);
        float2 tilt = float2(.017*(wear.y-.5),.019*(wear.z-.5) + .031*wear.w);
        n = walkReliefNormal(n, dx, dy, uvDx, uvDy, tilt);
    } else if (kind == JourneySurface::carvedBone) {
        float2 uv = v.uv;
        float grain = journeyNoise(uv*float2(317.17,33.71));
        float fine = 1.-smoothstep(.0009,.0047,max(length(uvDx),length(uvDy)));
        float shade = journeyFractal(uv*37.13);
        float relief = mix(.5,grain,fine);
        base *= .391 + .63*shade + .34*relief;
        n = walkReliefNormal(n,dx,dy,uvDx,uvDy,float2(.11*(relief-.5),.09*(shade-.5)));
    }
    WalkAtmosphere air = WalkAtmosphere(mat.maps.w);
    bool court = air == WalkAtmosphere::court;
    bool regional = air == WalkAtmosphere::regional;
    float3 L = f.sun.xyz;
    float skyWeight = saturate(n.y * .48 + .52);
    float3 hemi = mix(float3(.25,.215,.17),float3(.66,.76,.87),skyWeight);
    hemi *= 1 - .93 * v.ambientOcclusion;
    float visible = terrainVisibility(v.world, dx, dy, terrain, staticDepth);
    if (air == WalkAtmosphere::valley && hills.strength > 0.) {
        float3 local = (terrain.projection * float4(v.world,1.)).xyz;
        float edge = max(max(abs(local.x),abs(local.y)),abs(2.*local.z-1.));
        if (edge > .85) {
            float beyond = terrainVisibility(v.world, dx, dy, hills, hillDepth);
            visible = mix(visible,beyond,smoothstep(.85,.993,edge));
        }
    }
    float localCasters = daylightVisible(v.world + n*.0015, traveller, movingDepth, true)
        * actorVisibility(v.world + n*.004, dummy, dummyDepth, actorDetail, detailDepth);
    visible *= localCasters;
    float nl = saturate(dot(n,L));
    float3 direct = float3(2.1,1.70,1.28);
    if (court) {
        // Cool sky fill separates the shaded folds from the sunlit edge.
        // A nearby caster still occludes part of the bright sky when
        // an overhead pine has already blocked the direct solar beam.
        float flag = smoothstep(.4,.9,n.y) * (1.-smoothstep(.01,.10,abs(v.world.y)));
        float skyAccess = 1. - .46 * flag * (1. - localCasters);
        hemi *= float3(.46,.64,.83) * skyAccess;
        visible *= mix(.081,1.,pineGap(v.world,L));
        direct = float3(4.56,2.87,1.46);
    }
    if (regional) {
        float cover = traceShade(v.world, f.region);
        direct = f.region.key.rgb * (1.-.714*cover);
        hemi *= f.region.fill.rgb * (1.-float3(.33,.19,.04)*cover);
        // The local lamps are unshadowed. Let the baked sky access reduce
        // their diffuse bounce in cavities too, especially under furniture.
        float access = 1. - .89 * saturate(v.ambientOcclusion);
        hemi += access * journeyBounce(v.world, n, V, rough, f.region);
    }
    float3 light = hemi + visible*nl*direct + swordIncident(v.world,n,lamps);
    if (mat.maps.z != 0) light += visible * saturate(dot(-n,L)) * float3(.42,.55,.28);
    float3 h = normalize(L+V);
    float a2 = pow(clamp(rough,.12,.97),4);
    float denom = pow(max(.002,1 + (a2-1)*pow(saturate(dot(h,n)),2)),2);
    float gloss = min(3.0, a2/(3.14159 * denom)) * nl;
    float3 reflection = reflect(-V,n);
    constexpr sampler panorama(s_address::repeat,t_address::clamp_to_edge,filter::linear,mip_filter::linear);
    float grazing = pow(1-saturate(dot(n,V)),5);
    float3 radiance;
    if (finish == WalkSurface::fall) {
        radiance = fallingWater(v.uv, f.eyeTime.w, sky.sample(panorama,dawnUV(reflection),level(4)).rgb,visible);
    } else if (finish == WalkSurface::pool) {
        radiance = plungePool(v.uv, f.eyeTime.w, sky.sample(panorama,dawnUV(reflection),level(2)).rgb,grazing);
    } else if (water) {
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
    if (regional) {
        float2 response = kind == JourneySurface::riteCrack ? ruptureCentre(v.tint.xy, f.region.event) : v.uv;
        radiance = journeyRadiance(kind, radiance, mat.emission.rgb, v.world, response, n, V, f.eyeTime.w, f.region.event);
        radiance = passageLight(kind, radiance, v.world, n, V, L, v.uv, f.eyeTime.w, f.region);
        if (kind == JourneySurface::phoneDisplay) {
            radiance = phoneLight(albedo, v.uv, uvDx, uvDy, f.region.event.w)
                     + min(radiance, float3(.47)) * (.041 + .19 * grazing * grazing);
        }
        if (kind == JourneySurface::livingGlass || kind == JourneySurface::portraitGlass ||
            kind == JourneySurface::handsetGlass || kind == JourneySurface::bronzeGlass) {
            constexpr sampler glass(filter::linear, mip_filter::linear, address::clamp_to_edge);
            bool selfie = kind == JourneySurface::handsetGlass;
            float2 flip = float2(selfie ? -1. : 1., 1.);
            float2 feed = .5 + (v.uv - .5) * flip;
            float3 room = albedo.sample(glass, feed, gradient2d(uvDx*flip, uvDy*flip)).rgb;
            // Undo walkDisplay once before applying the air in front of the disk.
            float edge = smoothstep(.462,.501,length(v.uv-.5));
            float3 live = walkRadiance(room);
            if (selfie) {
                // Selfie viewfinder. Keep the live image underneath the
                // recording light and thin corner guides, even when tilted.
                float2 unit = float2(16.,9.);
                float2 margin = (.5-abs(v.uv-.5))*unit;
                float2 stroke = 1.-smoothstep(.014,.051,abs(margin-.381));
                float guide = max(stroke.x,stroke.y)*smoothstep(.305,.369,min(margin.x,margin.y))*
                              (1.-smoothstep(1.021,1.089,max(margin.x,margin.y)));
                float dotDist = length((v.uv-float2(.091,.123))*unit);
                float rec = 1.-smoothstep(.176,.232,dotDist);
                float angle = 1.-saturate(dot(n,V));
                float3 glare = sky.sample(panorama,dawnUV(reflection),level(1.)).rgb*f.region.sky.xyz;
                radiance = mix(live*1.19,glare,.047+.23*pow(angle,3.));
                radiance = mix(radiance,float3(1.33),.767*guide);
                radiance = mix(radiance,float3(2.21,.057,.013),rec);
            } else if (kind == JourneySurface::bronzeGlass) {
                // The circular chart already has the reflected handedness.
                // Only the metal's warmth and tarnished rim change the image.
                float stain = journeyNoise(61. * v.uv);
                float3 patina = float3(.142, .197, .137) * (.47 + .91 * stain);
                float3 bronze = live * float3(.92, .78, .61) + .058 * radiance;
                radiance = mix(bronze, patina, .83 * edge + .041 * stain);
            } else if (kind == JourneySurface::portraitGlass) {
                float age = f.region.event.w;
                float wave = length(v.uv-.5);
                float roll = journeyNoise(v.uv*11.+age*.57);
                float bloom = smoothstep(3.613,4.76,age-wave-.13*roll);
                float glint = exp(-abs(wave-1.12*(age-3.834))*17.);
                float3 silver = .134*radiance + float3(.076,.153,.236)*(.51+.67*roll+3.*glint);
                radiance = mix(silver,live,bloom*(1.-edge));
                radiance += float3(.17,.331,.277)*edge;
            } else {
                radiance = mix(live, float3(.31,.64,.92), edge * .88);
            }
        }
        if (kind == JourneySurface::movingGlass) {
            float3 environment = sky.sample(panorama,dawnUV(reflection),level(2)).rgb;
            float reflectance = .137+.713*pow(1.-saturate(dot(n,V)),4.);
            float vertical = .43+.57*smoothstep(-.12,.27,reflection.y);
            radiance = radiance*.49 + reflectance*vertical*environment*f.region.sky.xyz;
        }
        if (kind == JourneySurface::submerged) {
            radiance = pondLight(v.world,n,f.eyeTime.w,footprint,radiance);
        }
        if (kind == JourneySurface::irisGlaze) {
            float3 rx = dfdx(reflection), ry = dfdy(reflection);
            float cone = (dot(rx, rx) + dot(ry, ry)) / 24.;
            radiance += irisReflection(v.world, n, V, cone, f.region) * (1. - v.ambientOcclusion);
        }
        if (kind == JourneySurface::nephrite) {
            radiance = nephriteBody(radiance, v.uv, abs(uvDx) + abs(uvDy), dot(n,V));
        }
        if (kind == JourneySurface::calledShade) {
            radiance = callingShadow(radiance, v.uv, n, V, f.region.event.w);
        }
        if (kind == JourneySurface::inkEcho) {
            radiance = reflectedVoices(radiance, v.world.xz-f.region.event.xz, f.region.event.w,
                                      footprint, saturate(dot(n,V)));
        }
        if (kind == JourneySurface::medicineDregs) {
            float3 p = (v.world - f.region.event.xyz) * 313.;
            float grain = journeyNoise(p.xz + .83*p.y);
            float ash = smoothstep(.69,.913,grain) * furnaceScorch(f.region.event.w);
            radiance = radiance * (.431 + .713*grain) + ash * float3(.091,.053,.031);
        }
        if (kind == JourneySurface::soulMirror) {
            constexpr sampler chamber(filter::linear, mip_filter::linear, address::clamp_to_edge);
            float2 uv = v.uv - .5;
            // Bend only the interior. The rim coincides with the plane
            // used for clipping the scene and must not slide off the bezel.
            float2 feed = .5 + uv * (.953 + .188 * dot(uv, uv));
            float3 reflection = walkRadiance(albedo.sample(chamber, feed, gradient2d(uvDx,uvDy)).rgb);
            radiance = soulMirrorLight(v.uv, abs(uvDx) + abs(uvDy), reflection, radiance, n, V, L);
        }
        if (kind == JourneySurface::polished || kind == JourneySurface::nephrite || kind == JourneySurface::soulMirror) {
            radiance += journeyPolish(v.world, n, V, rough, f.region) * (1. - v.ambientOcclusion);
        }
        if (kind == JourneySurface::cityPane) {
            radiance = eveningWindow(radiance, v.uv, V, max(length(uvDx), length(uvDy)));
        }
        if (kind == JourneySurface::beacon) {
            float signal = beaconPower(f.region.stillAir < .5 ? f.eyeTime.w : 0.);
            radiance = .337*radiance + signal*float3(4.73,.091,.021);
        }
        if (kind == JourneySurface::canal) {
            radiance = canalLight(v.uv, radiance, f.region.stillAir < .5 ? f.eyeTime.w : 0.);
        }
        if (kind == JourneySurface::cityTraffic) {
            float bulb = smoothstep(.791,.817,v.tint.r);
            radiance += v.tint.rgb*(bulb*5.37);
        }
        if (kind == JourneySurface::forgedPlate) {
            float3 env = sky.sample(panorama,dawnUV(reflection),level(rough*6.)).rgb;
            radiance = lacquerLight(base,n,V,L,light,env*f.region.sky.xyz,visible,gloss,wear);
        }
        if (kind == JourneySurface::alloy) {
            float3 environment = sky.sample(panorama,dawnUV(reflection),level(3)).rgb;
            radiance = journeyAlloy(base,v.world,n,V,light,L,environment*f.region.sky.xyz,visible,rough);
        }
        if ((kind == JourneySurface::rainSlab || kind == JourneySurface::rainCourt) && n.y > .67) {
            auto film = RainFilm::puddle(v.world.xz, f.eyeTime.w, footprint);
            float3 normal = normalize(float3(film.slope.x,1.,film.slope.y));
            float grazingFilm = RainFilm::fresnel(dot(normal,V));
            float3 wet = radiance * (.53 + .26*film.grain) * (1.-.31*film.mask);
            float3 reflected;
            if (kind == JourneySurface::rainSlab && f.water.w > 0.) {
                // Only the upper plane is level with the fight. Keep the
                // fallback on the lower car park out of this projection.
                constexpr sampler sheet(filter::linear, mip_filter::linear, address::clamp_to_edge);
                float4 clip = f.projection * float4(v.world,1);
                float2 uv = .5 + float2(.5,-.5) * f.water.y * clip.xy / max(clip.w,.001);
                float2 slope = (f.projection * float4(normal.x,0.,normal.z,0.)).xy;
                uv += clamp(slope * float2(.19,-.19),float2(-.041),float2(.041));
                float mip = .53 + 2.03*(1.-film.mask) + 1.27*smoothstep(.013,.11,footprint);
                reflected = walkRadiance(albedo.sample(sheet,uv,level(mip)).rgb);
            } else {
                float3 ray = reflect(-V,normal);
                reflected = sky.sample(panorama,dawnUV(ray),level(4.3-1.71*film.mask)).rgb;
            }
            float reflectionWeight = (.17 + .83 * film.mask) * (.053 + .877 * grazingFilm);
            float3 shimmer = min(reflected,float3(4.7)) * float3(.91,.963,1.);
            radiance = mix(wet, shimmer, reflectionWeight);
        }
        if (kind == JourneySurface::water || lake || pool) {
            if (stream) {
                radiance = reflectedRiver(v.world, V, n, base, light, footprint, visible*gloss, f, albedo);
            } else {
                float3 environment = sky.sample(panorama,dawnUV(reflection),level(3)).rgb;
                radiance = journeyWater(v.world,V,n,base,environment,f.eyeTime.w,f.region);
            }
            if (lake) radiance += basinLight(v.world.xz - f.region.event.xz, f.region.event.w, footprint);
        }
    }
    // Each footprint is evaluated against the actual receiving surface.
    // A shoe in the air loses its small contact shadow independently of
    // the full actor's light-space projection.
    if (f.soleCount != 0 && n.y > .28) {
        float through = 1.;
        for (uint i = 0; i < f.soleCount; ++i) {
            float4 mark = soles[i].sole;
            float3 delta = v.world - mark.xyz;
            if (dot(delta.xz,delta.xz) > .221) continue;
            float4 shape = soles[i].axis;
            // Measure separation from the sole plane at this surface
            // point, so heel and toe still touch on an inclined path.
            delta.y -= dot(delta.xz, shape.xy) * shape.w;
            if (abs(delta.y) > .067) continue;
            float3 receiver = mark.xyz + delta * shape.z;
            float ambient = .27 * exp(-dot(delta.xz,delta.xz)*shape.z*shape.z*15.9)
                * (1.-smoothstep(.014,.067,abs(delta.y)));
            through *= (1.-underShoe(receiver, mark, shape.xy)) * (1.-ambient);
        }
        radiance *= through;
    }
    if (f.escortGround.w>0. && n.y>.3) {
        float3 offset=v.world-f.escortGround.xyz;
        float hem=exp(-dot(offset.xz,offset.xz)*17.);
        if (f.backGround.w > 0.) {
            float2 span = f.backGround.xz - f.escortGround.xz;
            float u = saturate(dot(offset.xz, span) / max(dot(span, span), 1.e-6));
            float2 radial = offset.xz - u * span;
            float width = mix(.356, .231, smoothstep(.64, 1., u));
            float shade = exp(-dot(radial, radial)/(width*width));
            hem = mix(hem, shade, f.backGround.w);
        }
        radiance*=1.-f.escortGround.w*hem*(1.-smoothstep(.025,.102,abs(offset.y)));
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
    if (air == WalkAtmosphere::valley) {
        if (f.springImpact.w > 0. && (finish == WalkSurface::pool || finish == WalkSurface::fall ||
                                    finish == WalkSurface::cliff || finish == WalkSurface::hillside)) {
            float mist = impactSpray(f.eyeTime.xyz, v.world, f.springImpact.xyz, f.eyeTime.w);
            radiance = mix(radiance, float3(.66, .8, .86), mist);
        }
        radiance = earlyMorning(radiance, v.world, f.eyeTime, L);
    }
    if (court) {
        // Raking sunlight on the wet flags. Sample the actual normals of
        // the stone so the gleam breaks across the scanned surface.
        float paving = (1.-smoothstep(.021,.085,abs(v.world.y))) * smoothstep(.62,.93,n.y);
        float halfAngle = saturate(dot(n,h));
        float sheen = pow(halfAngle, mix(91.,27.,rough)) * (.34+.66*grazing);
        radiance += float3(.82,.50,.19)*visible*sheen*paving;
        if (paving > 0 && (lamps.edgeColor.w > 0 || lamps.contactColor.w > 0)) {
            float3 steel = swordGlaze(v.world,n,V,rough,lamps.edge,lamps.edgeColor);
            float3 blow = swordGlaze(v.world,n,V,rough,lamps.contact,lamps.contactColor);
            radiance += .21*paving*(steel+blow);
        }
        radiance = courtAir(radiance,f.eyeTime.xyz,v.world,L,terrain,staticDepth);
    }
    if (regional) {
        // This opaque intermediate carries fog transmission in alpha to the
        // depth composite. The final picture is opaque again after SSAO.
        float opacity = 1.;
        if (kind == JourneySurface::formationEdge) {
            float4 edge = formationLight(v.world-f.region.event.xyz, f.region.event.w, dot(n,V));
            opacity = edge.a;
            radiance = edge.rgb;
        }
        if (kind == JourneySurface::leechRoot) {
            float4 fibre = livingRoot(v.uv, f.region.event.w, dot(n,V));
            opacity = fibre.a;
            radiance = fibre.rgb;
        }
        if (kind == JourneySurface::hush) {
            float4 seal = hushBoundary(v.world-f.region.event.xyz, dot(n,V), f.region.event.w, max(length(dx),length(dy)));
            opacity = seal.a;
            radiance = seal.rgb;
        }
        if (kind == JourneySurface::firePalm) {
            float4 fire = Liyuan::flame(radiance, v.uv, n, V, f.region.event.w, max(length(uvDx), length(uvDy)));
            opacity = fire.a;
            radiance = fire.rgb;
        }
        if (kind == JourneySurface::cinderWake) {
            float4 veil = Liyuan::surge(v.world-f.region.event.xyz, v.uv, f.region.event.w, max(length(dx), length(dy)));
            opacity = veil.a;
            radiance = veil.rgb;
        }
        if (kind == JourneySurface::flyingEarth) {
            float age = f.region.event.w - Liyuan::impact - .73 * v.uv.x;
            opacity = smoothstep(0.,.27,age) * (1. - smoothstep(.93,1.,age/(4.03+1.57*v.uv.y)));
        }
        if (kind == JourneySurface::swordWall) {
            float4 curtain = Liyuan::wall(v.world-f.region.event.xyz, v.uv, f.region.event.w, abs(uvDx.x)+abs(uvDy.x));
            opacity = curtain.a;
            radiance = curtain.rgb;
        }
        if (kind == JourneySurface::celestialMap) {
            float4 projectionLight = reliefLight(v.uv, n, V, v.world - f.region.event.xyz,
                                                 f.region.event.w, max(abs(uvDx.x), abs(uvDy.x)));
            opacity = projectionLight.a;
            radiance = projectionLight.rgb;
        }
        if (kind == JourneySurface::cinderCore) {
            float4 front = cinderFront(v.uv, v.world, n, V, f.region.event.w);
            opacity = front.w;
            radiance = front.rgb;
        }
        if (kind == JourneySurface::greyOmen) {
            float4 coil = circlingVapour(v.world - f.region.event.xyz, v.normal, -V, f.region.event.w);
            opacity = coil.a;
            radiance = coil.rgb;
        }
        if (kind == JourneySurface::medicineFire || kind == JourneySurface::furnaceSmoke) {
            float4 plume = furnaceColumn(v.world - f.region.event.xyz, v.normal, -V, f.region.event.w,
                                         kind == JourneySurface::furnaceSmoke, f.region.impactLight.w);
            opacity = plume.a;
            radiance = plume.rgb;
        }
        if (kind == JourneySurface::cinderFire) {
            float4 flame = cinderLight(v.uv, v.world, f.region.event.w);
            opacity = flame.w;
            radiance = flame.rgb;
        }
        if (kind == JourneySurface::splinter) {
            float4 flake = flyingShards(v.uv, f.region.event.w, radiance);
            opacity = flake.w;
            radiance = flake.rgb;
        }
        if (kind == JourneySurface::riteSmoke) {
            float4 smoke = scarletPlume(v.uv, v.world, f.region.event);
            opacity = smoke.w;
            radiance = smoke.rgb;
        }
        if (kind == JourneySurface::spiritSight) {
            float4 threadLight = witnessLight(v.uv, f.region.event.w);
            opacity = threadLight.a;
            radiance = threadLight.rgb;
        }
        if (kind == JourneySurface::starCurrent) {
            float4 current = starCurrent(v.uv, abs(uvDx) + abs(uvDy), mat.emission.rgb, f.region.event.w);
            opacity = current.a;
            radiance = current.rgb;
        }
        if (kind == JourneySurface::starCloud) {
            opacity = .41 + .381 * starSpread(f.region.event.w);
        }
        if (kind == JourneySurface::stillWater) {
            float3 environment = sky.sample(panorama,dawnUV(reflection),level(1.17)).rgb;
            float4 fold = stillWaterLight(v.world,n,V,environment*f.region.sky.xyz,max(length(dx),length(dy)));
            opacity = fold.a;
            radiance = fold.rgb;
        }
        if (kind == JourneySurface::quartz) {
            // The suspended material has real depth. Keep the centre
            // transmissive and let glancing reflections define the rim.
            float rim = pow(1. - saturate(abs(dot(n, V))), 3.);
            float3 prism = refract(-V, n, .682);
            float3 rimLight = sky.sample(panorama, dawnUV(reflection), level(.71)).rgb;
            float3 transmitted = sky.sample(panorama, dawnUV(prism), level(2.1)).rgb;
            float window = pow(saturate(dot(reflection, normalize(float3(-.57,.673,.51)))), 157.);
            float3 scatter = mix(float3(.071,.17,.187), float3(.571,.883,.987), rim);
            radiance = scatter * (.317 + .731 * transmitted) + (.23 + 1.07 * rim) * rimLight
                     + 1.97 * window * float3(1.,.97,.83) + 1.7 * visible * gloss;
            opacity = clamp(.29 + .53 * rim + .51 * window + .49 * visible * gloss, .25, .93);
        }
        if (kind == JourneySurface::gauze) {
            float2 footprint = abs(uvDx) + abs(uvDy);
            opacity = 1. - curtainTransmittance(v.uv, footprint, dot(n, V));
        }
        if (kind == JourneySurface::silkVeil) {
            float4 film = cultivationShell(v.world - f.region.event.xyz, n, V, f.region.event.w);
            opacity = film.a;
            radiance = .16 * radiance + film.rgb;
        }
        float4 air = journeyAir(radiance,v.world,f.eyeTime,L,f.region);
        float3 scene = shieldedSea(air.rgb, f.eyeTime.xyz, v.world-f.eyeTime.xyz, f.region);
        if (kind == JourneySurface::quartz || kind == JourneySurface::gauze || kind == JourneySurface::stillWater
            || kind == JourneySurface::silkVeil || kind == JourneySurface::celestialMap
            || kind == JourneySurface::starCurrent || kind == JourneySurface::starCloud || kind == JourneySurface::spiritSight
            || kind == JourneySurface::cinderCore || kind == JourneySurface::cinderFire || kind == JourneySurface::splinter
            || kind == JourneySurface::formationEdge || kind == JourneySurface::leechRoot
            || kind == JourneySurface::medicineFire || kind == JourneySurface::furnaceSmoke
            || kind == JourneySurface::greyOmen
            || kind == JourneySurface::hush || kind == JourneySurface::firePalm || kind == JourneySurface::cinderWake
            || kind == JourneySurface::swordWall || kind == JourneySurface::flyingEarth
            || kind == JourneySurface::riteSmoke) return float4(walkDisplay(scene), opacity);
        if (pool) {
            // See the moving carp through the surface looking down.
            // Reflection takes over at a shallow grazing angle.
            float rim = 1. - saturate(dot(V,n));
            return float4(walkDisplay(scene), mix(.32, .96, rim*rim));
        }
        if (kind == JourneySurface::rotorSweep) {
            return float4(walkDisplay(scene), rotorExposure(v.uv, f.region.event.w));
        }
        if (kind == JourneySurface::fineHair) {
            opacity = hairCoverage(v.uv, uvDx.x, uvDy.x) * v.tint.w;
            return float4(walkDisplay(scene), opacity);
        }
        return float4(walkDisplay(scene), air.a);
    }
    return float4(walkDisplay(radiance), mat.color.a);
}

struct DawnRay { float4 clip [[position]]; float2 ndc; };
vertex DawnRay walkSkyVertex(uint id [[vertex_id]]) {
    const float2 p[] = {float2(-1,-1),float2(3,-1),float2(-1,3)};
    return {float4(p[id],1,1),p[id]};
}
fragment float4 walkSkyFragment(DawnRay ray [[stage_in]], constant float4x4& inverseProjection [[buffer(0)]],
                                constant float4& eye [[buffer(1)]], texture2d<float> sky [[texture(0)]],
                                constant float4& sun [[buffer(2)]], constant JourneyLight& region [[buffer(3)]]) {
    float4 point = inverseProjection * float4(ray.ndc,1,1);
    float3 direction = normalize(point.xyz / point.w - eye.xyz);
    constexpr sampler panorama(s_address::repeat,t_address::clamp_to_edge,filter::linear);
    // Retain only the authored sky above the local terrain; soften the bottom against the air.
    float3 d = normalize(float3(direction.x,max(.023,direction.y),direction.z));
    float2 skyUV = dawnUV(d);
    // The valley HDR includes nearby treetops up to 15 degrees above its
    // photographic horizon. Keep that part out of the visible sky dome.
    if (sun.w == 0) skyUV.y *= .795;
    float3 rgb = sky.sample(panorama,skyUV).rgb;
    float horizon = 1 - smoothstep(-.04,.13,direction.y);
    if (sun.w == 2.) {
        float3 haze = sky.sample(panorama,skyUV,level(3.)).rgb;
        float3 skyDirection = passageHorizon(direction, eye.w, region.sky.w);
        rgb = journeySky(skyDirection, sun.xyz, haze, eye.w, region);
        rgb = journeyMist(rgb, eye.xyz, direction * 800., eye.w, region).rgb;
        rgb = journeyPlume(float4(rgb,1.),eye.xyz,direction*800.,eye.w,region).rgb;
        rgb = shieldedSea(rgb, eye.xyz, direction * 800., region);
        if (region.key.w==2.) rgb=goldenCurtain(rgb, direction, 800., eye.xyz, region.event);
        return float4(walkDisplay(rgb),1.);
    }
    rgb = mix(rgb,float3(.54,.605,.64),horizon*.70);
    if (sun.w > 0) {
        float cosSun = saturate(dot(direction,sun.xyz));
        float3 haze = float3(.47,.54,.58) + float3(.4,.22,.09)*pow(cosSun,4.);
        rgb = mix(rgb*float3(.78,.87,1.),haze, .71*(1.-smoothstep(.03,.55,direction.y)));
        rgb += float3(1,.71,.36)*(.18*pow(cosSun,29.)+.45*pow(cosSun,473.));
    }
    return float4(pow(max(rgb,0.0),float3(1.0/2.2)),1);
}
