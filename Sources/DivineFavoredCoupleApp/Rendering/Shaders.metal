#include <metal_stdlib>
#include "SwordLighting.metalh"
#include "Daylight.metalh"
#include "JourneyLighting.metalh"
using namespace metal;

// MARK: - Sprite Rendering

/// 精灵顶点输入结构
struct SpriteVertexIn {
    float2 position [[attribute(0)]];
    float2 texCoord [[attribute(1)]];
    float4 color [[attribute(2)]];
};

/// 精灵顶点输出/片段输入结构
struct SpriteVertexOut {
    float4 position [[position]];
    float2 texCoord;
    float4 color;
};

/// 精灵统一变量
struct SpriteUniforms {
    float4x4 projectionMatrix;
    float2 cameraOffset;      // 镜头偏移（shake）
    float cameraZoom;         // 镜头缩放
    float time;
};

/// 精灵顶点着色器
vertex SpriteVertexOut spriteVertexShader(
    SpriteVertexIn in [[stage_in]],
    constant SpriteUniforms& uniforms [[buffer(1)]]
) {
    SpriteVertexOut out;
    
    // 应用镜头缩放和偏移
    float2 pos = in.position * uniforms.cameraZoom + uniforms.cameraOffset;
    out.position = uniforms.projectionMatrix * float4(pos, 0.0, 1.0);
    out.texCoord = in.texCoord;
    out.color = in.color;
    
    return out;
}

/// 精灵片段着色器
fragment float4 spriteFragmentShader(
    SpriteVertexOut in [[stage_in]],
    texture2d<float> texture [[texture(0)]],
    sampler textureSampler [[sampler(0)]]
) {
    float4 texColor = texture.sample(textureSampler, in.texCoord);
    return texColor * in.color;
}

// MARK: - Legacy Vertex Structures (for compatibility)

/// 顶点输入结构
struct VertexIn {
    float3 position [[attribute(0)]];
    float2 texCoord [[attribute(1)]];
    float4 color [[attribute(2)]];
};

/// 顶点输出/片段输入结构
struct VertexOut {
    float4 position [[position]];
    float2 texCoord;
    float4 color;
};

/// 统一变量
struct Uniforms {
    float4x4 modelViewProjection;
    float time;
    float2 resolution;
};

/// 顶点着色器
vertex VertexOut vertexShader(
    VertexIn in [[stage_in]],
    constant Uniforms& uniforms [[buffer(1)]]
) {
    VertexOut out;
    out.position = uniforms.modelViewProjection * float4(in.position, 1.0);
    out.texCoord = in.texCoord;
    out.color = in.color;
    return out;
}

/// 片段着色器
fragment float4 fragmentShader(
    VertexOut in [[stage_in]],
    texture2d<float> texture [[texture(0)]],
    sampler textureSampler [[sampler(0)]]
) {
    float4 texColor = texture.sample(textureSampler, in.texCoord);
    return texColor * in.color;
}

struct Simple3DMaterial {
    float4 baseColor;
    float emissive;
    float3 padding;
};


fragment float4 simple3DFragmentShader(
    VertexOut in [[stage_in]],
    constant Simple3DMaterial& material [[buffer(0)]]
) {
    float3 faceShade = max(saturate(in.color.rgb), float3(0.015));
    float3 color = material.baseColor.rgb * faceShade;
    color += material.baseColor.rgb * material.emissive;
    return float4(color, material.baseColor.a);
}


fragment float4 textured3DFragmentShader(
    VertexOut in [[stage_in]],
    constant Simple3DMaterial& material [[buffer(0)]],
    texture2d<float> texture [[texture(0)]],
    sampler textureSampler [[sampler(0)]]
) {
    float4 texColor = texture.sample(textureSampler, in.texCoord);
    if (texColor.a < 0.035) {
        discard_fragment();
    }
    // Reference-projection layers are identity-critical. Keep them mostly unlit
    // and use vertex color only as a subtle curvature cue.
    float3 shade = mix(float3(1.0), max(saturate(in.color.rgb), float3(0.35)), 0.10);
    float3 color = texColor.rgb * material.baseColor.rgb * shade;
    color += texColor.rgb * material.emissive;
    return float4(color, texColor.a * material.baseColor.a);
}

/// 简单的全屏四边形顶点着色器（用于后处理）
vertex VertexOut fullscreenQuadVertex(uint vertexID [[vertex_id]]) {
    VertexOut out;

    // 生成全屏四边形的顶点
    float2 positions[4] = {
        float2(-1.0, -1.0),
        float2( 1.0, -1.0),
        float2(-1.0,  1.0),
        float2( 1.0,  1.0)
    };

    float2 texCoords[4] = {
        float2(0.0, 1.0),
        float2(1.0, 1.0),
        float2(0.0, 0.0),
        float2(1.0, 0.0)
    };

    out.position = float4(positions[vertexID], 0.0, 1.0);
    out.texCoord = texCoords[vertexID];
    out.color = float4(1.0);

    return out;
}

// MARK: - PostProcess Vertex (3D pipeline uses its own minimal vertex out)

/// 简单顶点结构 (用于后处理)
struct PostProcessVertexOut3D {
    float4 position [[position]];
    float2 texCoord;
};

/// Where the picture lies in a target that a frame is drawn into only in part: its top left `extent`, in the target's
/// coordinates. `halfTexel` keeps every tap inside it, so that nothing beyond the picture is ever read.
struct ContentRect {
    float2 extent;
    float2 halfTexel;
};

/// The target coordinates of `uv`, a position across the picture from 0 to 1.
static inline float2 pictureUV(float2 uv, constant ContentRect& rect) {
    return uv * rect.extent;
}

/// `targetUV` held to the picture.
static inline float2 inPicture(float2 targetUV, constant ContentRect& rect) {
    return clamp(targetUV, rect.halfTexel, rect.extent - rect.halfTexel);
}

/// 全屏四边形顶点着色器 (3D / PostProcess)
vertex PostProcessVertexOut3D fullscreenQuadVertexShader3D(uint vertexID [[vertex_id]]) {
    PostProcessVertexOut3D out;

    float2 positions[4] = {
        float2(-1.0, -1.0),
        float2( 1.0, -1.0),
        float2(-1.0,  1.0),
        float2( 1.0,  1.0)
    };

    float2 texCoords[4] = {
        float2(0.0, 1.0),
        float2(1.0, 1.0),
        float2(0.0, 0.0),
        float2(1.0, 0.0)
    };

    out.position = float4(positions[vertexID], 0.0, 1.0);
    out.texCoord = texCoords[vertexID];
    return out;
}

/// 发光效果片段着色器（用于抽卡出金演出）
fragment float4 glowFragmentShader(
    VertexOut in [[stage_in]],
    constant Uniforms& uniforms [[buffer(0)]]
) {
    float2 uv = in.texCoord;
    float2 center = float2(0.5, 0.5);
    float dist = distance(uv, center);

    // 脉冲发光效果
    float pulse = sin(uniforms.time * 3.0) * 0.5 + 0.5;
    float glow = smoothstep(0.5, 0.0, dist) * pulse;

    // 金色渐变
    float3 goldColor = mix(
        float3(1.0, 0.8, 0.2),
        float3(1.0, 0.6, 0.0),
        dist
    );

    return float4(goldColor * glow, glow);
}

/// 遮掩效果片段着色器
fragment float4 concealmentFragmentShader(
    VertexOut in [[stage_in]],
    constant Uniforms& uniforms [[buffer(0)]]
) {
    float2 uv = in.texCoord;

    // 波纹效果
    float wave = sin(uv.x * 20.0 + uniforms.time * 2.0) * 0.02;
    wave += sin(uv.y * 15.0 + uniforms.time * 1.5) * 0.02;

    // 紫色迷雾
    float3 mistColor = float3(0.4, 0.2, 0.6);
    float alpha = 0.3 + wave;

    return float4(mistColor, alpha);
}


// MARK: - Fog Post-Process Shader

/// 雾效统一变量
struct FogUniforms {
    float densityPermille;        // 雾密度 (0-1000)
    float3 fogColor;              // 雾颜色
    float2 noiseOffset;           // 噪声偏移（与 windPhase 联动）
    float depthStart;             // 雾开始深度 (0-1)
    float depthEnd;               // 雾结束深度 (0-1)
    float noiseScale;             // 噪声缩放
    float noiseSpeed;             // 噪声滚动速度
    float time;                   // 时间
    float fogMultiplier;          // 层级雾效乘数
};

// MARK: - Fog Overlay (Noise + DepthMask) Shader

/// 雾叠加统一变量（用于直接叠加雾层，不需要离屏 sceneTexture）
struct FogOverlayUniforms {
    float densityPermille;        // 0-1000
    float3 fogColor;              // 雾颜色
    float2 noiseOffset;           // 噪声偏移
    float depthStart;             // 雾开始深度 (0-1)
    float depthEnd;               // 雾结束深度 (0-1)
    float noiseScale;             // 噪声 UV 缩放
    float fogMultiplier;          // 额外乘数（预留）
};

/// 雾叠加片段着色器：采样 fog_noise + depth_mask，输出有透明度的雾颜色
fragment float4 fogOverlayFragmentShader(
    VertexOut in [[stage_in]],
    texture2d<float> noiseTexture [[texture(0)]],
    texture2d<float> depthMaskTexture [[texture(1)]],
    sampler textureSampler [[sampler(0)]],
    constant FogOverlayUniforms& uniforms [[buffer(0)]]
) {
    float2 uv = in.texCoord;

    // 深度：默认用屏幕 y（上方更远），再乘一个 depth mask（可由 pack/程序化提供）
    float depth = 1.0 - uv.y;
    float depthMask = depthMaskTexture.sample(textureSampler, uv).r;
    depth *= depthMask;

    // 基础雾量：随深度增长
    float fogFactor = saturate((depth - uniforms.depthStart) / (uniforms.depthEnd - uniforms.depthStart));

    // 噪声：让雾“活着”
    float2 noiseUV = uv * uniforms.noiseScale + uniforms.noiseOffset;
    float noiseValue = noiseTexture.sample(textureSampler, noiseUV).r; // 0..1
    float noiseMod = 0.75 + noiseValue * 0.6;
    fogFactor *= noiseMod;

    // 密度 + 额外乘数
    fogFactor *= (uniforms.densityPermille / 1000.0) * uniforms.fogMultiplier;
    fogFactor = saturate(fogFactor);

    return float4(uniforms.fogColor, fogFactor);
}

/// 简单噪声函数
float hash(float2 p) {
    return fract(sin(dot(p, float2(127.1, 311.7))) * 43758.5453);
}

float noise(float2 p) {
    float2 i = floor(p);
    float2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    
    float a = hash(i);
    float b = hash(i + float2(1.0, 0.0));
    float c = hash(i + float2(0.0, 1.0));
    float d = hash(i + float2(1.0, 1.0));
    
    return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

/// 分形噪声（多层叠加）
float fbm(float2 p, int octaves) {
    float value = 0.0;
    float amplitude = 0.5;
    float frequency = 1.0;
    
    for (int i = 0; i < octaves; i++) {
        value += amplitude * noise(p * frequency);
        amplitude *= 0.5;
        frequency *= 2.0;
    }
    
    return value;
}

/// 涡流扰动
float2 vortexDisturbance(float2 uv, float time, float strength) {
    float angle = fbm(uv * 3.0 + time * 0.1, 3) * 6.28318;
    return float2(cos(angle), sin(angle)) * strength;
}

/// 深度雾效片段着色器
/// Requirements: 1.2.1 - 远处更浓，近处更清
fragment float4 depthFogFragmentShader(
    SpriteVertexOut in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant FogUniforms& uniforms [[buffer(0)]]
) {
    // 采样场景颜色
    float4 sceneColor = sceneTexture.sample(textureSampler, in.texCoord);
    
    // 使用 Y 坐标模拟深度（上方更远）
    float depth = 1.0 - in.texCoord.y;
    
    // Property 3: 雾密度梯度 - 深度越大雾越浓
    float fogFactor = saturate((depth - uniforms.depthStart) / (uniforms.depthEnd - uniforms.depthStart));
    
    // 应用层级雾效乘数 (Property 4)
    fogFactor *= uniforms.fogMultiplier;
    
    // 应用总体密度
    fogFactor *= uniforms.densityPermille / 1000.0;
    
    // 混合雾颜色
    float3 finalColor = mix(sceneColor.rgb, uniforms.fogColor, fogFactor);
    
    return float4(finalColor, sceneColor.a);
}

/// 流动雾效片段着色器
/// Requirements: 1.2.2 - 噪声滚动 + 微弱涡流扰动
fragment float4 flowFogFragmentShader(
    SpriteVertexOut in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant FogUniforms& uniforms [[buffer(0)]]
) {
    // 采样场景颜色
    float4 sceneColor = sceneTexture.sample(textureSampler, in.texCoord);
    
    // 使用 Y 坐标模拟深度
    float depth = 1.0 - in.texCoord.y;
    
    // 基础雾因子
    float baseFogFactor = saturate((depth - uniforms.depthStart) / (uniforms.depthEnd - uniforms.depthStart));
    baseFogFactor *= uniforms.fogMultiplier;
    baseFogFactor *= uniforms.densityPermille / 1000.0;
    
    // 噪声滚动 UV
    float2 noiseUV = in.texCoord * uniforms.noiseScale;
    noiseUV += uniforms.noiseOffset;
    noiseUV.x += uniforms.time * uniforms.noiseSpeed * 0.01;  // 慢速滚动
    
    // 添加微弱涡流扰动
    float2 vortex = vortexDisturbance(in.texCoord, uniforms.time, 0.02);
    noiseUV += vortex;
    
    // 分形噪声
    float noiseValue = fbm(noiseUV, 4);
    
    // 噪声调制雾密度
    float fogFactor = baseFogFactor * (0.7 + noiseValue * 0.6);
    fogFactor = saturate(fogFactor);
    
    // 混合雾颜色
    float3 finalColor = mix(sceneColor.rgb, uniforms.fogColor, fogFactor);
    
    return float4(finalColor, sceneColor.a);
}

// MARK: - God Rays Shader

/// God Rays 统一变量
struct GodRayUniforms {
    float2 lightPosition;         // 光源位置 (归一化 0-1)
    float intensityPermille;      // 强度 (0-1000)
    int samples;                  // 采样数
    float decay;                  // 衰减
    float density;                // 密度
    float weight;                 // 权重
    float exposure;               // 曝光
};

/// God Rays 片段着色器
/// Requirements: 12.1, 12.2, 12.3 - 从右上方向渲染，中等强度
fragment float4 godRaysFragmentShader(
    SpriteVertexOut in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    texture2d<float> occlusionTexture [[texture(1)]],
    sampler textureSampler [[sampler(0)]],
    constant GodRayUniforms& uniforms [[buffer(0)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, in.texCoord);
    
    // 从当前像素到光源的方向
    float2 deltaTexCoord = in.texCoord - uniforms.lightPosition;
    deltaTexCoord *= 1.0 / float(uniforms.samples) * uniforms.density;
    
    float2 texCoord = in.texCoord;
    float illuminationDecay = 1.0;
    float3 godRays = float3(0.0);
    
    // 径向模糊采样
    for (int i = 0; i < uniforms.samples; i++) {
        texCoord -= deltaTexCoord;
        
        // 采样遮挡纹理（云隙遮罩）
        float4 sampleColor = occlusionTexture.sample(textureSampler, texCoord);
        
        // 只取亮度
        float brightness = dot(sampleColor.rgb, float3(0.299, 0.587, 0.114));
        
        // 累加光线
        godRays += brightness * illuminationDecay * uniforms.weight;
        
        // 衰减
        illuminationDecay *= uniforms.decay;
    }
    
    // 应用强度和曝光
    float intensity = uniforms.intensityPermille / 1000.0;
    godRays *= uniforms.exposure * intensity;
    
    // 金色调光线（神秘感）
    float3 godRayColor = float3(1.0, 0.95, 0.8) * godRays;
    
    // 叠加到场景
    float3 finalColor = sceneColor.rgb + godRayColor;
    
    return float4(finalColor, sceneColor.a);
}

// MARK: - God Rays (Occlusion) - PP Variant

fragment float4 godRaysFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    texture2d<float> occlusionTexture [[texture(1)]],
    sampler textureSampler [[sampler(0)]],
    constant GodRayUniforms& uniforms [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]],
    constant ContentRect& occlusion [[buffer(2)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, picture), picture));

    // The rays are marched across the picture, towards the light where it is in the picture.
    float2 deltaTexCoord = in.texCoord - uniforms.lightPosition;
    deltaTexCoord *= 1.0 / float(uniforms.samples) * uniforms.density;

    float2 texCoord = in.texCoord;
    float illuminationDecay = 1.0;
    float3 godRays = float3(0.0);

    for (int i = 0; i < uniforms.samples; i++) {
        texCoord -= deltaTexCoord;
        float4 sampleColor = occlusionTexture.sample(textureSampler,
                                                     inPicture(pictureUV(texCoord, occlusion), occlusion));
        float brightness = dot(sampleColor.rgb, float3(0.299, 0.587, 0.114));
        godRays += brightness * illuminationDecay * uniforms.weight;
        illuminationDecay *= uniforms.decay;
    }
    
    float intensity = uniforms.intensityPermille / 1000.0;
    godRays *= uniforms.exposure * intensity;
    
    float3 godRayColor = float3(1.0, 0.95, 0.8) * godRays;
    float3 finalColor = sceneColor.rgb + godRayColor;
    return float4(finalColor, sceneColor.a);
}

// MARK: - Occlusion Extract (Half-Res)

struct OcclusionExtractUniformsPP {
    float threshold;   // e.g. 0.55
    float knee;        // e.g. 0.25
    float intensity;   // multiplier
    float _pad;
};

fragment float4 occlusionExtractFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant OcclusionExtractUniformsPP& u [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    float3 c = sceneTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, picture), picture)).rgb;
    float luma = dot(c, float3(0.2126, 0.7152, 0.0722));
    
    // soft threshold (knee)
    float x = luma - u.threshold;
    float soft = saturate(x / max(0.0001, u.knee));
    float m = soft * soft;
    
    float v = saturate(m * u.intensity);
    return float4(v, v, v, 1.0);
}

/// 简化版 God Rays（无遮挡纹理）
fragment float4 godRaysSimpleFragmentShader(
    SpriteVertexOut in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant GodRayUniforms& uniforms [[buffer(0)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, in.texCoord);
    
    // 到光源的距离
    float dist = distance(in.texCoord, uniforms.lightPosition);
    
    // 简单的径向渐变光线
    float rayStrength = 1.0 - saturate(dist * 1.5);
    rayStrength = pow(rayStrength, 2.0);
    
    // 添加噪声变化
    float noiseVal = noise(in.texCoord * 20.0 + uniforms.lightPosition * 10.0);
    rayStrength *= (0.8 + noiseVal * 0.4);
    
    // 应用强度
    float intensity = uniforms.intensityPermille / 1000.0;
    rayStrength *= intensity;
    
    // 金色调光线
    float3 godRayColor = float3(1.0, 0.95, 0.8) * rayStrength * 0.3;
    
    // 叠加到场景
    float3 finalColor = sceneColor.rgb + godRayColor;
    
    return float4(finalColor, sceneColor.a);
}

// MARK: - Vignette Post-Process Shader

/// 暗角统一变量
struct VignetteUniforms {
    float intensityPermille;      // 暗角强度 (0-1000)
    float radius;                 // 暗角半径
    float softness;               // 暗角柔和度
    float glowIntensityPermille;  // 光晕强度 (0-1000)
    float4 glowColor;             // 光晕颜色 (xyz) + pad (w)
    float exposure;               // 曝光（乘数）
    float contrast;               // 对比（围绕 0.5）
    float saturation;             // 饱和度
    uint tonemapMode;             // 0=none, 1=ACES, 2=Hable
    float temperature;            // -1 cooler .. +1 warmer
    float tint;                   // -1 magenta .. +1 green
    float lutStrength;            // 0..1
    float _pad0;                  // 对齐
};

inline float3 tonemapACES(float3 x) {
    // Narkowicz 2015 – ACES Filmic (approx)
    const float a = 2.51;
    const float b = 0.03;
    const float c = 2.43;
    const float d = 0.59;
    const float e = 0.14;
    return saturate((x * (a * x + b)) / (x * (c * x + d) + e));
}

inline float3 tonemapHable(float3 x) {
    // Hable/Uncharted2 filmic curve
    const float A = 0.15;
    const float B = 0.50;
    const float C = 0.10;
    const float D = 0.20;
    const float E = 0.02;
    const float F = 0.30;

    float3 num = x * (A * x + C * B) + D * E;
    float3 den = x * (A * x + B) + D * F;
    float3 y = (num / den) - (E / F);

    const float W = 11.2;
    float white = ((W * (A * W + C * B) + D * E) / (W * (A * W + B) + D * F)) - (E / F);
    y /= max(white, 1e-4);
    return saturate(y);
}

inline float3 applyTonemap(float3 hdr, uint mode) {
    if (mode == 1u) { return tonemapACES(hdr); }
    if (mode == 2u) { return tonemapHable(hdr); }
    // none: still clamp for LDR output
    return saturate(hdr);
}

inline float3 whiteBalanceMul(float temperature, float tint) {
    // Lightweight artistic WB (good enough for now; later can upgrade to Kelvin/tint matrix).
    float t = clamp(temperature, -1.0, 1.0);
    float g = clamp(tint, -1.0, 1.0);

    // Temperature: warm -> more R, less B; cool -> opposite.
    float3 wb = float3(1.0 + 0.10 * t, 1.0, 1.0 - 0.10 * t);
    // Tint: green-magenta axis (boost G, slightly reduce R/B to keep energy stable).
    wb *= float3(1.0 - 0.05 * g, 1.0 + 0.10 * g, 1.0 - 0.05 * g);
    return max(wb, float3(0.0));
}

inline float3 applyLUT3D(float3 c, texture3d<float> lutTexture, sampler s, float strength) {
    float k = saturate(strength);
    if (k <= 0.0001) { return c; }
    float size = float(lutTexture.get_width());
    float3 uvw = saturate(c) * ((size - 1.0) / size) + (0.5 / size);
    float3 looked = lutTexture.sample(s, uvw).rgb;
    return mix(c, looked, k);
}

/// 暗角+光晕片段着色器
fragment float4 vignetteFragmentShader(
    SpriteVertexOut in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant VignetteUniforms& uniforms [[buffer(0)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, in.texCoord);
    
    // Tonemap + Color grading (LDR output)
    float3 hdr = max(sceneColor.rgb, 0.0) * max(0.0, uniforms.exposure);
    hdr *= whiteBalanceMul(uniforms.temperature, uniforms.tint);
    float3 graded = applyTonemap(hdr, uniforms.tonemapMode);
    graded = (graded - 0.5) * uniforms.contrast + 0.5;
    float luma = dot(graded, float3(0.2126, 0.7152, 0.0722));
    graded = mix(float3(luma), graded, uniforms.saturation);
    graded = saturate(graded);
    
    // 计算到中心的距离
    float2 center = float2(0.5, 0.5);
    float dist = distance(in.texCoord, center);
    
    // 暗角效果
    float vignetteIntensity = uniforms.intensityPermille / 1000.0;
    float vignette = smoothstep(uniforms.radius, uniforms.radius - uniforms.softness, dist);
    vignette = mix(1.0, vignette, vignetteIntensity);
    
    // 光晕效果（从中心向外发光）
    float glowIntensity = uniforms.glowIntensityPermille / 1000.0;
    float glow = smoothstep(0.5, 0.0, dist) * glowIntensity;
    
    // 应用效果
    float3 finalColor = graded * vignette;
    finalColor += uniforms.glowColor.xyz * glow;
    
    return float4(finalColor, sceneColor.a);
}

// MARK: - Halo Shader (角色光晕)

/// 光晕统一变量
struct HaloUniforms {
    float intensityPermille;      // 光晕强度 (0-1000)
    float3 haloColor;             // 光晕颜色
    float radius;                 // 光晕半径
    float softness;               // 光晕柔和度
    float2 center;                // 光晕中心位置
};

/// 光晕片段着色器
fragment float4 haloFragmentShader(
    SpriteVertexOut in [[stage_in]],
    constant HaloUniforms& uniforms [[buffer(0)]]
) {
    float dist = distance(in.texCoord, uniforms.center);
    float intensity = uniforms.intensityPermille / 1000.0;
    
    // 柔和的光晕衰减
    float halo = smoothstep(uniforms.radius, uniforms.radius - uniforms.softness, dist);
    halo *= intensity;
    
    return float4(uniforms.haloColor * halo, halo);
}


// MARK: - 3D Character Rendering Shaders
// Merged from Character3DShaders.metal for SPM compatibility

// MARK: - 3D Constants

constant float PI_3D = 3.14159265359;
constant int MAX_BONES = 68;
constant int MAX_LIGHTS = 4;

// MARK: - 3D Data Structures

/// 角色顶点输入
struct CharacterVertexIn {
    float3 position [[attribute(0)]];
    float3 normal [[attribute(1)]];
    float4 tangent [[attribute(2)]];
    float2 uv [[attribute(3)]];
    uint4 boneIndices [[attribute(4)]];
    float4 boneWeights [[attribute(5)]];
    short4 lidMicrometres [[attribute(6)]];
    float occlusion [[attribute(7)]];
    float strandOffset [[attribute(8)]];
};

// Vertex output and fragment input share all varyings. The authored material
// requests UVs and the smooth normal at positions within the same pixel.
template<typename UV, typename Normal>
struct CharacterVaryings {
    float4 position [[position]];
    float3 worldPosition;
    Normal worldNormal;
    float3 worldTangent;
    float3 worldBitangent;
    UV uv;
    float3 viewDirection;
    float occlusion;
    float strandScale;
    float restX;
    float cheek;
    float freeLock;
};

using CharacterVertexOut = CharacterVaryings<float2, float3>;
using CharacterUV = interpolant<float2, interpolation::perspective>;
using CharacterNormal = interpolant<float3, interpolation::perspective>;
using CharacterFragmentIn = CharacterVaryings<CharacterUV, CharacterNormal>;

/// 头发顶点输入
struct HairVertexIn {
    float3 position [[attribute(0)]];
    float3 direction [[attribute(1)]];
    float2 uv [[attribute(2)]];
    uint strandId [[attribute(3)]];
};

/// 头发顶点输出
struct HairVertexOut {
    float4 position [[position]];
    float3 worldPosition;
    float3 hairDirection;
    float2 uv;
    float3 viewDirection;
    float strandFactor;
};

/// 衣物顶点输入
struct ClothVertexIn {
    float3 position [[attribute(0)]];
    float3 normal [[attribute(1)]];
    float2 uv [[attribute(2)]];
    uint layer [[attribute(3)]];
};

/// 衣物顶点输出
struct ClothVertexOut {
    float4 position [[position]];
    float3 worldPosition;
    float3 worldNormal;
    float2 uv;
    float3 viewDirection;
    float layerFactor;
};

/// 角色统一变量
struct CharacterUniforms {
    float4x4 modelMatrix;
    float4x4 viewProjectionMatrix;
    float3x3 normalMatrix;
    float3 cameraPosition;
    float time;
    float groundContact;
    float2 viewportSize;
    float4 footCorrection; // roll cosine, sine, stance lift, on the road
    float4 roadSlope; // distance to the nearest station, slope before and after
    uint2 forelockRange; // first and past-last wind slot in the skinned vertex stream
    float lidOverride; // negative selects the automatic blink
    uint wearingFaceGuard;
    float4 stageWeights; // brow, speech, composure, presence of a bound face table
    float lipPress;
};

/// 光源结构
struct Light {
    int type;           // 0 = directional, 1 = point
    float3 position;    // direction for directional, position for point
    float3 color;
    float intensity;
    float radius;
};

/// 光照统一变量
struct LightingUniforms {
    Light lights[MAX_LIGHTS];
    float3 ambientColor;
    float3 rimLightDirection;
    float rimLightIntensity;
    int activeLightCount;
    float courtLight;
    float awakening;
    float blush;
    float2 irisTravel;
};

/// 材质统一变量
struct MaterialUniforms {
    float3 albedo;
    float metallic;
    float roughness;
    float ao;
    float3 emissive;
    float subsurfaceScattering;
    float anisotropy;
    float sheen;
    float translucency;
    float padding;
};

/// 阴影统一变量（Shadow Map）
struct ShadowUniforms {
    float4x4 lightViewProjectionMatrix;
    float strength;    // 0..1
    float bias;        // depth bias
    float2 texelSize;  // 1/size for PCF
};

float computeShadowFactor(
    float3 worldPos,
    constant ShadowUniforms& s,
    depth2d<float> shadowMap,
    float2 depthGradient = float2(0.),
    float tapSpacing = 1.
) {
    if (s.strength <= 0.0001) { return 1.0; }

    float4 lp = s.lightViewProjectionMatrix * float4(worldPos, 1.0);
    float3 ndc = lp.xyz / max(1e-6, lp.w);
    float2 uv = float2(.5 + .5 * ndc.x, .5 - .5 * ndc.y);
    float depth = ndc.z;

    // Outside shadow map -> unshadowed (avoid clipping artifacts)
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0 || depth < 0 || depth > 1) {
        return 1.0;
    }

    constexpr sampler ds(address::clamp_to_edge, filter::linear, compare_func::less_equal);
    // A bilinear lookup compares four texels against one depth. Each neighbour
    // can be almost a full texel away on both axes. Account for that footprint
    // while keeping the contact bias unchanged on a face normal to the light.
    float footprint = dot(abs(depthGradient), s.texelSize);
    float occlusion = 0.0;
    float w = 0.0;
    // A wider spacing keeps the same nine comparison taps.
    for (int y = -1; y <= 1; y++) {
        for (int x = -1; x <= 1; x++) {
            float2 duv = float2(float(x), float(y)) * (tapSpacing * s.texelSize);
            // Interpolate the visibility of neighbouring texels. Interpolating
            // raw depths first makes a hair's shadow jump across the cheek.
            float receiver = depth + dot(duv, depthGradient);
            occlusion += 1 - shadowMap.sample_compare(ds, uv + duv, receiver - s.bias - footprint);
            w += 1.0;
        }
    }
    occlusion = (w > 0.0) ? (occlusion / w) : 0.0;
    return 1.0 - occlusion * s.strength;
}

/// 骨骼矩阵缓冲区
struct BoneMatrices {
    float4x4 bones[MAX_BONES];
};

// MARK: - 3D Utility Functions

/// Fresnel-Schlick 近似
float3 fresnelSchlick3D(float cosTheta, float3 F0) {
    return F0 + (1.0 - F0) * pow(saturate(1.0 - cosTheta), 5.0);
}

/// GGX 法线分布函数
float distributionGGX3D(float3 N, float3 H, float roughness) {
    float a = roughness * roughness;
    float a2 = a * a;
    float NdotH = max(dot(N, H), 0.0);
    float NdotH2 = NdotH * NdotH;
    
    float num = a2;
    float denom = (NdotH2 * (a2 - 1.0) + 1.0);
    denom = PI_3D * denom * denom;
    
    return num / denom;
}

/// Smith's Schlick-GGX 几何函数
float geometrySchlickGGX3D(float NdotV, float roughness) {
    float r = (roughness + 1.0);
    float k = (r * r) / 8.0;
    
    float num = NdotV;
    float denom = NdotV * (1.0 - k) + k;
    
    return num / denom;
}

/// Smith 几何函数
float geometrySmith3D(float3 N, float3 V, float3 L, float roughness) {
    float NdotV = max(dot(N, V), 0.0);
    float NdotL = max(dot(N, L), 0.0);
    float ggx2 = geometrySchlickGGX3D(NdotV, roughness);
    float ggx1 = geometrySchlickGGX3D(NdotL, roughness);
    
    return ggx1 * ggx2;
}

// MARK: - Skin SSS Functions

/// 次表面散射近似 (Burley's diffuse)
float3 subsurfaceScatteringApprox(float3 N, float3 L, float3 V, float3 albedo, float sss) {
    float NdotL = dot(N, L);
    
    // Wrap lighting for softer shadows
    float wrapDiffuse = saturate((NdotL + sss) / (1.0 + sss));
    
    // 背光散射
    float3 H = normalize(L + N * sss);
    float VdotH = saturate(dot(V, -H));
    float backScatter = pow(VdotH, 2.0) * sss;
    
    // 皮肤红色调散射
    float3 scatterColor = float3(1.0, 0.4, 0.25);
    float3 scatter = scatterColor * backScatter * albedo;
    
    return albedo * wrapDiffuse + scatter;
}

/// 皮肤 BRDF
float3 skinBRDF(float3 N, float3 V, float3 L, MaterialUniforms material) {
    float3 H = normalize(V + L);
    
    float NdotL = max(dot(N, L), 0.0);
    float NdotV = max(dot(N, V), 0.0);
    float VdotH = max(dot(V, H), 0.0);
    
    float3 F0 = float3(0.04);
    float3 F = fresnelSchlick3D(VdotH, F0);
    float D = distributionGGX3D(N, H, material.roughness);
    float G = geometrySmith3D(N, V, L, material.roughness);
    
    float3 numerator = D * G * F;
    float denominator = 4.0 * NdotV * NdotL + 0.0001;
    float3 specular = numerator / denominator;
    
    float3 kD = (1.0 - F) * (1.0 - material.metallic);
    float3 diffuse = subsurfaceScatteringApprox(N, L, V, material.albedo, material.subsurfaceScattering);
    
    return (kD * diffuse + specular) * NdotL;
}

// MARK: - Hair Kajiya-Kay Functions

/// Kajiya-Kay 各向异性高光
float kajiyaKaySpecular(float3 T, float3 H, float exponent) {
    float TdotH = dot(T, H);
    float sinTH = sqrt(1.0 - TdotH * TdotH);
    return pow(sinTH, exponent);
}

/// 头发 BRDF (Kajiya-Kay 模型)
float3 hairBRDF(float3 T, float3 V, float3 L, MaterialUniforms material) {
    float3 H = normalize(V + L);
    
    float primarySpec = kajiyaKaySpecular(T, H, 80.0);
    float3 primaryColor = float3(1.0, 1.0, 1.0) * primarySpec;
    
    float3 T2 = T + float3(0.0, 0.05, 0.0);
    float secondarySpec = kajiyaKaySpecular(normalize(T2), H, 20.0);
    float3 secondaryColor = material.albedo * secondarySpec * 0.5;
    
    float TdotL = dot(T, L);
    float diffuse = sqrt(1.0 - TdotL * TdotL);
    float3 diffuseColor = material.albedo * diffuse;
    
    float backLight = saturate(-dot(normalize(V + L * 0.5), L));
    float3 translucencyColor = material.albedo * backLight * material.translucency;
    
    return diffuseColor + primaryColor * 0.3 + secondaryColor + translucencyColor;
}

// MARK: - Cloth Sheen Functions

/// Charlie sheen 分布
float charlieD(float roughness, float NdotH) {
    float invAlpha = 1.0 / roughness;
    float cos2h = NdotH * NdotH;
    float sin2h = max(1.0 - cos2h, 0.0078125);
    return (2.0 + invAlpha) * pow(sin2h, invAlpha * 0.5) / (2.0 * PI_3D);
}

/// 布料 BRDF (带光泽)
float3 clothBRDF(float3 N, float3 V, float3 L, MaterialUniforms material) {
    float3 H = normalize(V + L);
    
    float NdotL = max(dot(N, L), 0.0);
    float NdotV = max(dot(N, V), 0.0);
    float NdotH = max(dot(N, H), 0.0);
    
    float3 diffuse = material.albedo / PI_3D;
    
    float sheenD = charlieD(material.roughness, NdotH);
    float3 sheenColor = mix(float3(1.0), material.albedo, 0.5);
    float3 sheen = sheenColor * sheenD * material.sheen;
    
    float backLight = saturate(-dot(N, L));
    float3 translucency = material.albedo * backLight * material.translucency * 0.5;
    
    float fresnel = pow(1.0 - NdotV, 3.0) * 0.2;
    
    return (diffuse + sheen + translucency) * NdotL + material.albedo * fresnel * 0.1;
}

// MARK: - Rim Light

/// 边缘光计算
float3 calculateRimLight(float3 N, float3 V, float3 rimDirection, float intensity, float3 color) {
    float rim = 1.0 - saturate(dot(N, V));
    rim = pow(rim, 3.0);
    float dirFactor = saturate(dot(N, rimDirection) * 0.5 + 0.5);
    return color * rim * intensity * dirFactor;
}

// MARK: - 3D Vertex Shaders

// Shared by the key light, the main lens and the sole-clearance probe.
static float4 fitToStreet(float4 posed, thread float3& normal, thread float3& tangent,
                          constant CharacterUniforms& uniforms) {
    float4 foot = uniforms.footCorrection;
    float fit = foot.w * (1 - smoothstep(.19, .69, posed.y));
    if (fit > 0) {
        // Roll into the turn at the shoulders, with the planted foot flat.
        float2x2 unroll(float2(foot.x, foot.y), float2(-foot.y, foot.x));
        posed.xy = mix(posed.xy, unroll * posed.xy, fit);
        normal.xy = mix(normal.xy, unroll * normal.xy, fit);
        tangent.xy = mix(tangent.xy, unroll * tangent.xy, fit);
    }
    float4 world = uniforms.modelMatrix * posed;
    normal = uniforms.normalMatrix * normal;
    tangent = uniforms.normalMatrix * tangent;
    if (fit > 0) {
        float3 bend = uniforms.roadSlope.xyz;
        float distance = uniforms.modelMatrix[3].z - world.z;
        float beyond = max(0.0, distance - bend.x) - max(0.0, -bend.x);
        float rise = distance * bend.y + beyond * (bend.z - bend.y);
        world.y += fit * (foot.z + rise);
        float slope = fit * (distance < bend.x ? bend.y : bend.z);
        normal.z += slope * normal.y;
        tangent.y -= slope * tangent.z;
    }
    return world;
}

// Project the two axes of the strip through the perspective divide. Only the
// component normal to the projected tangent contributes to its visible width.
// Expand a subpixel strip in XY and reduce its opacity by the same ratio.
// The world position, depth, lookup row and shadow silhouette stay unchanged.
inline float strandFootprint(thread float4& clip, float4 along, float4 offset, float2 viewport) {
    if (clip.w <= 1.e-4 || any(viewport <= 0)) return 1;
    float2 ndc = clip.xy / clip.w;
    float2 axis = (along.xy - ndc * along.w) * viewport;
    float lengthSquared = dot(axis, axis);
    if (lengthSquared < 1.e-7) return 1;
    float2 normal = float2(-axis.y, axis.x) * rsqrt(lengthSquared);
    float2 pixels = .5 * viewport / clip.w;
    float width = dot(normal, (offset.xy - ndc * offset.w) * pixels);
    // A 1.75-pixel support keeps the core of the soft profile on a sample
    // when the centre falls halfway between adjacent pixels.
    constexpr float minRadius = .875;
    if (abs(width) >= minRadius) return 1;
    clip.xy += normal * (copysign(minRadius, width) - width) / pixels;
    return abs(width) / minRadius;
}

// The two sculpted margins already roll towards each other before they
// meet. A linear blend of those poses consumes too much of the aperture
// in the middle of a blink. Retain the slow departure from rest and put
// the extra travel near lid contact. The cubic stays monotone and fixes
// both endpoints. Authored holds are absolute sculpt weights.
inline float lidClosure(float time, float authored) {
    if (authored >= 0.) return saturate(authored);
    float phase = fmod(time, 4.65);
    float travel = smoothstep(2.52, 2.61, phase) * (1. - smoothstep(2.64, 2.80, phase));
    return travel - .56 * travel * travel * (1. - travel);
}

// Both passes follow the closed sculpt and the curved path of the lid margin.
// The auxiliary shape reaches full weight only at half closure.
inline float3 lidDisplacement(short4 micrometres, float closure) {
    float4 motion = float4(micrometres) * 1.e-6;
    float3 delta = motion.xyz * closure;
    delta.z += motion.w * (4. * closure * (1. - closure));
    return delta;
}

// The swept cards and the fine guards bend from the brow. The guide table
// is indexed through the two submeshes' connected components. Slot zero is
// reserved for the backing and all vertices between the two draw ranges.
inline float3 forelockBend(float3 rest, float4 tip, float4x4 skin,
                           constant CharacterUniforms& uniforms, thread float3& slope) {
    // A damped response in the world remains aligned with the wind as
    // the head turns. Project it along the local arc of the forehead.
    float3 outward = normalize(float3(rest.x, 0., min(-.025, rest.z)));
    float3 along = float3(-outward.z, 0., outward.x);
    float3 azimuth = (uniforms.modelMatrix * (skin * float4(along, 0.))).xyz;
    float3 radial = (uniforms.modelMatrix * (skin * float4(outward, 0.))).xyz;
    float sweep = dot(normalize(azimuth), tip.xyz);
    float lift = max(0., dot(normalize(radial), tip.xyz)) * .31 + abs(sweep) * .14;
    float3 excursion = along * sweep + outward * lift;

    // Free end of a cantilever under a transverse load. The derivative
    // vanishes where the lock emerges. The small shortening term absorbs
    // second-order stretch at the tip. Keep the root and the cap rigid.
    constexpr float freeLength = .062;
    float t = saturate(1. - (rest.y - tip.w) / freeLength);
    float t2 = t * t;
    float bend = .5 * t2 * (3. - t);
    float compression = dot(excursion, excursion) * (.6 / freeLength);
    float3 displacement = excursion * bend;
    displacement.y += compression * t2 * t;
    slope = -1.5 * t * (2. - t) / freeLength * excursion;
    slope.y -= 3. * compression * t2 / freeLength;
    return displacement;
}

// Long guard hairs bow over the split tips of the temple locks. A
// partially transparent ribbon still writes depth, so crossing it
// would cut off several fine strands along one line. Keep the bend in
// bind space for both passes. Its value and derivative vanish at each end.
inline float3 cheekCurl(float3 rest, float tipHeight, thread float3& slope) {
    float loose = 1. - smoothstep(1.519, 1.534, tipHeight);
    // The long return on her left sweeps inward across the cheek.
    // The opposite fall runs vertically beside the ear.
    loose *= mix(.12, 1., 1. - smoothstep(-.024, .024, rest.x));
    float span = max(.06, 1.616 - tipHeight);
    float u = saturate((rest.y - tipHeight) / span);
    float arch = 4. * u * (1. - u);
    float3 curl = float3(.32 * sign(rest.x), 0., -1.);
    curl *= loose * (.017 + .00175 * sin(790. * tipHeight));
    slope += curl * (8. * arch * (1. - 2. * u) / span);
    return curl * (arch * arch);
}

// The arena mask pins the hair close to the lining between the brow
// and cheek. Fade pressure off at both edges, leaving the free ends
// exposed. Apply the product rule to the slope used by both passes.
inline float3 fitUnderSilver(float height, float3 shift, thread float3& slope) {
    bool lower = height < 1.55;
    float rate = lower ? (1. / .042) : (-1. / .027);
    float t = saturate((height - (lower ? 1.474 : 1.617)) * rate);
    float scale = 1. - .90 * t*t*(3. - 2.*t);
    slope = scale * slope - (5.4 * rate * t * (1. - t)) * shift;
    return scale * shift;
}

// The back of the skirt passes over the lifted heel, the front over
// the leading knee. Work below the sash, preserving both sewn edges.
// Apply the differential to the tangent and its cofactor to the normal.
inline void gatherSkirt(float3 rest, float4 shape, thread float4& p, thread float3& n, thread float3& tangent) {
    float drop = shape.x, front = shape.y, back = shape.z;
    float tuck = saturate(front / .11);
    float u = saturate((.93 - rest.y) / .89);
    float a = saturate((1.062 - rest.y) / .294);
    float b = saturate((.081 - rest.z) / .138);
    float hem = a*a*(3. - 2.*a);
    float face = b*b*(3. - 2.*b);
    float dHem = -6.*a*(1.-a)/.294;
    float dFace = -6.*b*(1.-b)/.138;
    float phase = 23.*rest.y + 13.*rest.x;
    float ripple = 21.*rest.x + 3.*rest.y;
    float dx = tuck*(.054*sin(6.3*rest.x)+.01*cos(phase));
    float dz = back - (back+front)*face - .009*tuck*sin(ripple);
    p.xyz += float3(hem*dx, drop*u, hem*dz);
    float3 i = float3(1.+hem*tuck*(.3402*cos(6.3*rest.x)-.13*sin(phase)), 0.,
                      -.189*hem*tuck*cos(ripple));
    float3 j = float3(dHem*dx - .23*hem*tuck*sin(phase), (u>0. && u<1.) ? 1.-drop/.89 : 1.,
                      dHem*dz - .027*hem*tuck*cos(ripple));
    float3 k = float3(0.,0.,1.-hem*(back+front)*dFace);
    tangent = float3x3(i,j,k)*tangent;
    n = float3x3(cross(j,k), cross(k,i), cross(i,j))*n;
}

// The face and shadow passes use the same bent cloth. The arc is
// measured from the wrist in skinned metres. Inside the cuff neither
// coordinates nor frames change. Beyond the arc the folds run straight.
struct ChapterCloth {
    float4 shape;
    float4 wrist; // xyz pivot, w total angle in radians
    float4 grain;
    float4 fall;
};

inline void hangSleeve(constant ChapterCloth& cloth, thread float4& p,
                       thread float3& n, thread float3& tangent) {
    float3 u = cloth.grain.xyz, v = cloth.fall.xyz;
    float3 d = p.xyz - cloth.wrist.xyz;
    float t = dot(d, u) - .116;
    if (t <= 0. || cloth.wrist.w <= 0.) return;
    // Limit the radial thickness smoothly. The inside pleats cannot
    // collapse onto the axis, even at the peak of the recoil.
    constexpr float span = .238;
    float offset = dot(d, v) - .016;
    float inv = rsqrt(1. + (offset/.087)*(offset/.087));
    float thickness = offset * inv;
    float rate = inv*inv*inv;
    float k = cloth.wrist.w / span;
    float arc = min(t, span), loose = t - arc;
    float angle = k * arc;
    float s = sin(angle), c = cos(angle);
    // Stable displacements at the first and final subframes.
    float sinc = angle > .001 ? s/angle : 1. - angle*angle/6.;
    float sag = s/(1. + c);
    float radiusSin = arc*sinc - thickness*s;
    p.xyz += u*(radiusSin + loose*c - t) + v*(radiusSin*sag + loose*s);

    // Jacobian expressed in (grain, fall, binormal). Transform tangent
    // by J and normal by its cofactor to retain the weave and highlights.
    float scale = t < span ? 1. - thickness*k : 1.;
    float xx = scale*c, yx = scale*s, xy = -rate*s, yy = 1.-rate*(1.-c);
    float det = xx*yy - xy*yx;
    float tx = dot(tangent,u), ty = dot(tangent,v);
    tangent += u*((xx-1.)*tx + xy*ty) + v*(yx*tx + (yy-1.)*ty);
    float nx = dot(n,u), ny = dot(n,v);
    n = det*n + u*((yy-det)*nx - yx*ny) + v*((xx-det)*ny - xy*nx);
}

// A bind-space delta and change of tangent frame for each fitted key.
// The original normals already include fine creases and UV seams.
struct FaceKey {
    short4 browTravel;
    short4 browTurn;
    short4 mouthTravel;
    short4 mouthTurn;
    short4 composedTravel;
    short4 composedTurn;
    short4 halfClosure;
    short4 fullClosure;
};

inline float3 turnFacialVector(float3 value, float3 rotation) {
    float squared = dot(rotation, rotation);
    if (squared < 1.e-12) return value;
    float angle = sqrt(squared);
    float3 axis = rotation / angle;
    float c;
    float s = sincos(angle, c);
    return c * value + s * cross(axis, value) + (1. - c) * axis * dot(axis, value);
}

// The contour is fitted in the same neutral metres as the closed lip
// target. Transform the tangent and normal by the derivative and
// its cofactor so the highlight travels with the vermilion rim.
inline float2 lipRamp(float lo, float hi, float x) {
    float u = saturate((x - lo) / (hi - lo));
    return float2(u*u*(3. - 2.*u), 6.*u*(1. - u)/(hi - lo));
}

inline void purseLips(FaceKey key, float amount, thread float3& p, thread float3& n, thread float3& t) {
    // Only the skin carries the composed pose. Teeth and gums share
    // speech poses, but remain stationary under a closed-lip press.
    if (amount <= 0. || all(key.composedTravel.xyz == short3(0))) return;
    float x = abs(p.x), y = p.y - 1.494;
    if (x >= .036 || abs(y) >= .021 || p.z >= -.089) return;
    float2 side = lipRamp(.020, .036, x);
    float2 high = lipRamp(.006, .021, abs(y));
    float2 depth = lipRamp(.089, .101, -p.z);
    float2 corner = lipRamp(.004, .021, x);
    float a = 1. - side.x, b = 1. - high.x;
    float f = a*b*depth.x*amount;
    float3 df = amount*float3(-sign(p.x)*side.y*b*depth.x,
                              -sign(y)*high.y*a*depth.x, -a*b*depth.y);
    float3 press = float3(-.087*p.x, .00117 - .00531*corner.x, -.00283 + .00147*corner.x);
    float3 dx = float3(-.087, float2(-.00531, .00147)*corner.y*sign(p.x));
    float3 u = float3(1,0,0) + f*dx + press*df.x;
    float3 v = float3(0,1,0) + press*df.y;
    float3 w = float3(0,0,1) + press*df.z;
    p += f*press;
    n = normalize(float3x3(cross(v,w), cross(w,u), cross(u,v))*n);
    t = float3x3(u,v,w)*t;
    t = normalize(t - n*dot(t,n));
}

inline void performFace(FaceKey key, float3 weights, thread float3& position,
                        thread float3& normal, thread float3& tangent) {
    float3 displacement = weights.x * float3(key.browTravel.xyz) +
                          weights.y * float3(key.mouthTravel.xyz) + weights.z * float3(key.composedTravel.xyz);
    float3 turn = weights.x * float3(key.browTurn.xyz) +
                  weights.y * float3(key.mouthTurn.xyz) + weights.z * float3(key.composedTurn.xyz);
    position += displacement * 1.e-6;
    normal = turnFacialVector(normal, turn * 1.e-4);
    tangent = turnFacialVector(tangent, turn * 1.e-4);
}

// Rotation vectors are relative to the same unsplit bind surface. The
// fourth channel is the local change in occlusion, without the hair bake.
inline void followLid(FaceKey key, float phase, thread float3& normal,
                      thread float3& tangent, thread float& occlusion) {
    float4 middle = float4(key.halfClosure);
    float4 frame = phase <= .5 ? (2. * phase) * middle
                              : mix(middle, float4(key.fullClosure), 2. * phase - 1.);
    normal = turnFacialVector(normal, frame.xyz * 1.e-4);
    tangent = turnFacialVector(tangent, frame.xyz * 1.e-4);
    occlusion = saturate(occlusion + frame.w * 1.e-4);
}

// DCC-authored meshes share CharacterVertex for every surface. Rest/inverse
// bind transforms and four normalised weights come from the exported armature.
vertex CharacterVertexOut authoredCharacterVertexShader(
    uint vid [[vertex_id]],
    device const uchar* windSlots [[buffer(4)]],
    constant float4* windTips [[buffer(5)]],
    CharacterVertexIn in [[stage_in]],
    constant CharacterUniforms& uniforms [[buffer(1)]],
    device const float4x4* bones [[buffer(2)]],
    constant ChapterCloth& cloth [[buffer(6)]],
    device const ushort* faceSlots [[buffer(7)]],
    device const FaceKey* faceKeys [[buffer(8)]]
) {
    float4 collar = cloth.shape;
    float4x4 skin = bones[in.boneIndices.x] * in.boneWeights.x
                  + bones[in.boneIndices.y] * in.boneWeights.y
                  + bones[in.boneIndices.z] * in.boneWeights.z
                  + bones[in.boneIndices.w] * in.boneWeights.w;
    // At the nape, transfer the head's remaining influence smoothly to
    // the chest. Only the long back layers bind a non-zero collar weight.
    if (collar.w == 0. && collar.z > 0. && in.position.y < 1.508) {
        uint head = uint(collar.x), chest = uint(collar.y);
        float weight = dot(select(float4(0.), in.boneWeights, in.boneIndices == head), float4(1.));
        float transfer = (1. - smoothstep(1.393, 1.508, in.position.y)) * weight * collar.z;
        skin += (bones[chest] - bones[head]) * transfer;
    }
    float blink = lidClosure(uniforms.time, uniforms.lidOverride);
    float3 rest = in.position + lidDisplacement(in.lidMicrometres, blink);
    float3 axisNormal = in.normal;
    float3 axisTangent = in.tangent.xyz;
    float shade = in.occlusion;
    bool performing = any(uniforms.stageWeights.xyz > 0.);
    if (uniforms.stageWeights.w > 0. && (performing || blink > 0. || uniforms.lipPress > 0.)) {
        ushort slot = faceSlots[vid];
        if (slot != 0) {
            FaceKey key = faceKeys[slot];
            if (blink > 0.) followLid(key, blink, axisNormal, axisTangent, shade);
            if (performing) performFace(key, uniforms.stageWeights.xyz, rest, axisNormal, axisTangent);
            if (uniforms.lipPress > 0.) purseLips(key, uniforms.lipPress, rest, axisNormal, axisTangent);
        }
    }
    float4 posed = skin * float4(rest, 1);
    if (uniforms.groundContact > 0.5) posed.y = max(posed.y, .008);
    float3 slope = 0.;
    uint guide = 0;
    if (vid >= uniforms.forelockRange.x && vid < uniforms.forelockRange.y) {
        guide = windSlots[vid - uniforms.forelockRange.x];
        if (guide != 0) {
            float3 shift = forelockBend(in.position, windTips[guide], skin, uniforms, slope);
            if (in.strandOffset != 0.) {
                shift += cheekCurl(in.position, windTips[guide].w, slope);
            }
            if (uniforms.wearingFaceGuard != 0) {
                shift = fitUnderSilver(in.position.y, shift, slope);
            }
            posed += skin * float4(shift, 0.);
        }
    }
    // Transform the tangent by the bend Jacobian and the normal by its
    // inverse transpose. Both passes use the same pose and wind sample.
    float3 bentNormal = axisNormal;
    bentNormal.y -= dot(slope, axisNormal) / (1. + slope.y);
    float3 normal = (skin * float4(bentNormal, 0)).xyz;
    float3 tangent = (skin * float4(axisTangent + slope * axisTangent.y, 0)).xyz;
    if (collar.w > 0.) gatherSkirt(in.position, collar, posed, normal, tangent);
    if (cloth.wrist.w > 0.) hangSleeve(cloth, posed, normal, tangent);
    float4 world = fitToStreet(posed, normal, tangent, uniforms);
    normal = normalize(normal);
    tangent = normalize(tangent);
    CharacterVertexOut out;
    out.position = uniforms.viewProjectionMatrix * world;
    out.worldPosition = world.xyz;
    out.worldNormal = normal; out.worldTangent = tangent;
    out.worldBitangent = cross(normal,tangent) * in.tangent.w;
    out.uv = in.uv;
    out.viewDirection = normalize(uniforms.cameraPosition-world.xyz);
    out.occlusion = shade;
    out.strandScale = 1;
    out.restX = in.position.x;
    // Use rest coordinates so the warmth follows the cheek and ear
    // through a bow. The two pads stay clear of the lower lid.
    float sideFace = abs(in.position.x);
    float height = in.position.y - 1.524 - .21 * (sideFace - .041);
    float2 pad = float2((sideFace - .041) / .029, height / .016);
    float cheek = exp(-dot(pad, pad)) * smoothstep(.044,.089,-in.position.z);
    cheek *= 1. - smoothstep(1.536, 1.548, in.position.y);
    float3 ear = (float3(abs(in.position.x), in.position.yz) - float3(.076, 1.535, -.012))
               / float3(.014, .027, .019);
    float pinna = exp(-dot(ear, ear)) * smoothstep(.056, .069, abs(in.position.x));
    out.cheek = max(.63 * cheek, .87 * pinna);
    out.freeLock = guide != 0 ? 1. : 0.;
    if (in.strandOffset != 0 && uniforms.viewportSize.x > 0) {
        float3 side = cross(in.tangent.xyz, in.normal) * in.strandOffset;
        side += slope * side.y;
        float4 edge = uniforms.modelMatrix * (skin * float4(side, 0));
        out.strandScale = strandFootprint(out.position, uniforms.viewProjectionMatrix * float4(tangent, 0),
                                         uniforms.viewProjectionMatrix * edge, uniforms.viewportSize);
    }
    return out;
}

// Keep the identifiers and layout aligned with CharacterSurfaceUniforms.Finish.
enum class CharacterFinish : uint { skin = 1, hair, cloth, hard, eye, mouth, chasedSilver };

struct CharacterSurfaceUniforms {
    float3 color;
    float metallic;
    float roughness;
    CharacterFinish finish;
    uint hasDetail;
    float cloudDissolve;
    uint hasSkinResponse;
    uint hasStrandCoverage;
    float fibreVariance;
    float3 cloudLens;
    float3 cloudCentre;
    uint isForelock;
    float4 ceremonialDye;
    float4 reflectionProbe;
};

// Where the lens's line of sight through `p` passes nearest her middle, measured from her middle. Every surface on one
// line of sight reads the same point, so the cloud takes them together.
inline float3 cloudSight(float3 p, constant CharacterSurfaceUniforms& surface) {
    float3 sight = normalize(p - surface.cloudLens);
    float3 toward = surface.cloudCentre - surface.cloudLens;
    return sight * dot(toward, sight) - toward;
}

inline float fbm3D(float3 p, int octaves, float lacunarity, float persistence);

// Drifts of cloud about her middle, metres from it: near 0 where she goes first, near 1 where she goes last, spread
// evenly enough between that the cloud takes her at the pace it is given. The noise is mostly in its middle, which the
// ramp spreads over the whole way; the little of it beyond the ramp's ends keeps a share of its own slope, so it is
// spread over the first and last hundredth instead of lumped at 0 and 1: no line of sight goes the instant the cloud
// starts, and none waits for its end.
inline float cloudFolds(float3 offset) {
    float noise = fbm3D(offset * 5.2 + float3(3.1, 1.7, 5.3), 3, 2.03, .5);
    return mix(smoothstep(.17, .83, noise), noise, .06);
}

// The drifts erode the lit figure and her cast shadow along the main lens's lines of sight, so a hole opens onto the
// world behind her and never onto the inside of her clothes or a limb they hide; all of her is gone at 1. What is left
// turns to mist where it is about to go, like the fringe of a cloud catching the light: the result is 1 at the eroding
// edge, falling to 0 a little way inside the figure, and 0 wherever nothing erodes. The fringe gathers as the cloud
// does, over its first tenth, so the cloud's first frame turns no part of her to mist at once.
inline float cloudCoverage(float3 p, constant CharacterSurfaceUniforms& surface) {
    float amount = surface.cloudDissolve;
    if (amount <= 0) return 0;
    float folds = cloudFolds(cloudSight(p, surface));
    if (folds <= amount) discard_fragment();
    return (1 - smoothstep(amount, amount + .11, folds)) * smoothstep(0., .11, amount);
}

// A pixel can see multiple layers of hair and part of a sleeve. Sampling an
// implicit mip from neighbouring lanes gave different results on repeated
// draws of the same pose. Measure the current triangle's UV span within this
// pixel for both the colour and shadow passes. Keep anisotropic filtering.
struct CharacterFootprint {
    float2 centre;
    gradient2d gradients;
    float acrossFibres;
};

// Estimate slope variance on this triangle, including at a silhouette
// where adjacent lanes may be shading another primitive. A half-pixel
// span about the pixel centre gives a symmetric normal derivative.
inline float normalSpread(CharacterNormal field) {
    float3 dx = normalize(field.interpolate_at_offset(float2(.75, .5)))
              - normalize(field.interpolate_at_offset(float2(.25, .5)));
    float3 dy = normalize(field.interpolate_at_offset(float2(.5, .75)))
              - normalize(field.interpolate_at_offset(float2(.5, .25)));
    return 4. * (dot(dx, dx) + dot(dy, dy));
}

inline CharacterFootprint characterFootprint(CharacterUV chart) {
    // Metal's offsets start at the top left. These symmetric half-pixel
    // intervals stay inside the pixel. Convert each difference to UV/pixel.
    float2 dx = chart.interpolate_at_offset(float2(.75, .5)) - chart.interpolate_at_offset(float2(.25, .5));
    float2 dy = chart.interpolate_at_offset(float2(.5, .75)) - chart.interpolate_at_offset(float2(.5, .25));
    // Use the same per-primitive footprint for sampling and the glint.
    // Its transverse length is invariant under a roll of the camera.
    return {chart.interpolate_at_center(), gradient2d(2 * dx, 2 * dy), 2 * length(float2(dx.x, dy.x))};
}

// For fine hair, V indexes a coverage profile for the particular fibre width. A mip of
// that lookup table would average narrow and broad hairs and turn the tips into dots.
inline float4 costumeSample(constant CharacterSurfaceUniforms& surface, texture2d<float> map,
                            sampler imageSampler, CharacterFootprint point) {
    if (surface.finish == CharacterFinish::hair && surface.hasDetail == 0) return map.sample(imageSampler, point.centre, level(0));
    float4 sampleValue = map.sample(imageSampler, point.centre, point.gradients);
    if (surface.isForelock) {
        // The brow atlas opens into wisps before the very last
        // transparent section. Let the forehead show through the
        // less dense fibres, keeping the opaque cores and fine tips.
        // The shadow and colour passes sample the same footprint.
        float v = point.centre.y;
        float split = smoothstep(.012, .112, v) * (1. - smoothstep(.137, .236, v));
        float alpha = sampleValue.a;
        sampleValue.a *= 1. - .46 * split * (1. - alpha * alpha);
        // Let light filter through the shoulders of the comb, before
        // the divided fibres at the tips. A single ply attenuates less
        // than the stacked roots. Keep the last wisps unchanged.
        float shoulder = smoothstep(.14, .265, v) * (1. - smoothstep(.34, .52, v));
        float edge = abs(2. * fract(8. * point.centre.x) - 1.);
        sampleValue.a *= 1. - mix(.074, .197, smoothstep(.18, .85, edge)) * shoulder;
        // Leave room for the final diagonal UV cut on each ribbon.
        // Follow the pigmented fibres at the feathered tip and fade
        // the short overlapping roots before their transverse seam.
        float taper = mix(.046, .088, smoothstep(.002, .019, sampleValue.g));
        sampleValue.a *= smoothstep(.022, taper, v) * (1. - smoothstep(.959, .996, v));
    }
    return sampleValue;
}

inline float hairCoverage(constant CharacterSurfaceUniforms& surface, float alpha) {
    if (surface.finish != CharacterFinish::hair) return 1.0;
    // Solid hair has alpha 1. Fine strands encode their area directly, while the broader
    // cards have filaments packed densely into the alpha atlas.
    // The atlas already integrates the projected widths. Preserve the
    // half-covered pixels at the tips instead of thresholding them twice.
    float coverage = alpha;
    if (surface.hasDetail) {
        // Several short shafts overlap in each root texel. Account for
        // that second layer as the bundle thickens, keeping the integrated
        // width of single, isolated tips and the full backing unchanged.
        float overlap = smoothstep(.24, .67, alpha);
        // The fringe mesh already has a physical lining under the locks.
        if (!surface.isForelock) coverage += alpha * (1. - alpha) * overlap;
    }
    if (coverage < .065) discard_fragment();
    return coverage;
}

// In the groom atlas U runs across a lock. V and the individually modelled fibres' direct
// strand tangents follow the comb. A pair of lobes catches cool skylight and warmer backlight.
inline float3 combHighlight(float3 strand, float3 halfway, float roughness) {
    float cosine = dot(strand, halfway);
    float shift = .171 * (roughness - .48);
    // A lock contains fibres running in slightly different directions. Convolve
    // both Gaussian lobes with that spread. Scaling by the ratio of widths
    // keeps the area of each profile as the highlight becomes broader.
    float polish = 1. - smoothstep(.27, .486, roughness);
    float spread = (.43 - .282 * polish) * roughness;
    float2 width = float2(.068, .232);
    float2 inverseWidth = rsqrt(width * width + spread * spread);
    float2 offset = (cosine + float2(-.041, .129) + shift) * inverseWidth;
    float2 lobe = width * inverseWidth * exp(-offset * offset);
    // A narrow surface return sits above a softer, warmer reflection
    // inside the bundle. Preserve both when the individual hairs merge.
    float3 primary = float3(.059, .062, .067) + float3(.263, .27, .297) * polish * polish;
    return (1.0 - roughness) * (primary * lobe.x + float3(.021, .013, .009) * lobe.y);
}

// Silk spreads a reflected light farther across its warp. Project the
// halfway vector into a frame perpendicular to the normal-map slope.
inline float satinDistribution(float3 n, float3 h, float3 weft, float roughness) {
    float3 warp = cross(n, weft);
    float scale = dot(warp, warp);
    if (scale < 1.e-5) return distributionGGX3D(n, h, roughness);
    warp *= rsqrt(scale);
    float alpha = max(.115, roughness * roughness);
    float aspect = mix(1.73, 1., smoothstep(.42, .68, roughness));
    float3 p = float3(dot(h, cross(warp, n)) / (alpha * aspect),
                      dot(h, warp) * aspect / alpha, dot(n, h));
    float d = max(.001, dot(p, p));
    return 1. / (M_PI_F * alpha * alpha * d * d);
}

// Average the wrapped diffuse response over a short interval in N·L.
// Only directions straddling the terminator need a correction. Integrating
// the lit part of the interval gives a quadratic with matching slopes at
// both ends, preserving the fully lit side and the deep shadow.
inline float wrappedSkinDiffuse(float cosine, float wrap) {
    constexpr float halfWidth = .36;
    float centre = cosine + wrap;
    float overlap = max(halfWidth - abs(centre), 0.);
    return (max(centre, 0.) + overlap * overlap / (4. * halfWidth)) / (1. + wrap);
}

// Thin convex tissue scatters light from the far side of the fold.
// Use the unperturbed normal so the glow does not follow individual pores.
// Enclosed surfaces and the fully lit side receive no extra energy.
inline float3 skinBackscatter(float cosine, float thin, float bend, float openness, float facing) {
    float back = 1. - smoothstep(-.86, .49, cosine);
    float rim = smoothstep(.042, .29, bend);
    // Head-on, light travels through more tissue. Limit the stronger
    // return to short paths at the silhouette of the ear, nose and cheek.
    float path = 1. - .84 * smoothstep(.08, .78, facing);
    float reach = thin * (.45 + .55 * rim) + .12 * rim;
    return float3(.105, .052, .036) * (path * back * reach * openness);
}

// A grazing reflection needs a clear path both to the surface and
// back out. The opposing wall of a rolled skin fold blocks that path.
inline float skinHorizon(float occlusion, float facing) {
    float wall = smoothstep(.026, .31, occlusion);
    return 1. - .87 * wall * (1. - smoothstep(.12, .63, facing));
}

// Return warm diffuse light only where both the rest-pose cavity map
// and the actual occluders describe a fold.
inline float3 skinFoldBounce(float occlusion, float poreLight) {
    float returnPath = (1. - poreLight) * smoothstep(.23, .79, occlusion);
    return float3(.104, .068, .057) * returnPath;
}

// Light returning through thin skin at the rim of a fold travels a
// shorter path than light scattered out of the centre of the cavity.
inline float3 skinRimScatter(float occlusion, float poreLight, float curvature, float facing) {
    float rim = smoothstep(.15, .58, occlusion) * (1. - smoothstep(.88, 1., occlusion));
    // Spread the stronger return over a wider range of angles. Keep
    // its midpoint fixed as the cheek turns away from the camera.
    float grazing = 1. - smoothstep(.035, .935, abs(facing));
    float path = (.62 + .38 * smoothstep(.04, .42, curvature)) * (1. - poreLight);
    // A thin curved rim takes some colour from the lit tissue behind
    // it. Taper before the occlusion reaches the interior of the cavity.
    return float3(.295, .164, .124) * (rim * grazing * path);
}

// The static gallery and ring are captured in linear light, with a
// transparent upper hemisphere. Intersect the current ray with the
// curved wall or the sand first, then sample in capture coordinates.
inline float3 silverReflection(texture2d<float> gallery, sampler env,
                               float4 probe, float3 here, float3 ray,
                               float roughness, float3 sky) {
    float3 delta = here - probe.xyz;
    float a = dot(ray.xz, ray.xz);
    float b = dot(delta.xz, ray.xz);
    float c = dot(delta.xz, delta.xz) - probe.w * probe.w;
    float wall = (sqrt(max(0., b*b - a*c)) - b) / max(a, .00001);
    float reach = a > .00001 ? min(wall, 100.) : 100.;
    if (ray.y < -.001) reach = min(reach, (1.555 + delta.y) / -ray.y);
    float3 direction = normalize(delta + max(.01, reach) * ray);
    float spread = 1.24 * roughness * roughness;
    float lod = clamp(log2(max(1., float(gallery.get_width()) * spread * .15915494)), 0., 4.);
    float4 sample = gallery.sample(env, dawnUV(direction), level(lod));
    return sample.rgb + sky * (1. - sample.a);
}

// In a covered scene the upper opening, the walls and the floor occupy
// different parts of the reflection. Integrate the horizon across the
// width of the specular lobe. In the open air we sample the real sky.
inline float3 coveredSurround(float3 ray, float roughness) {
    float spread = max(.065, roughness * roughness * 2.);
    float sky = smoothstep(.09 - spread, .09 + spread, ray.y);
    float floor = 1. - smoothstep(-.59 - spread, -.59 + spread, ray.y);
    float window = smoothstep(-.81 - spread, -.81 + spread, ray.x)
                 * (1. - smoothstep(.41 - spread, .41 + spread, ray.x));
    float3 lower = mix(float3(.036, .041, .051), float3(.219, .157, .119), floor);
    float3 upper = mix(float3(.331, .389, .435), float3(1.18, 1.214, 1.27), window);
    // A narrow return from the upright window edge catches the
    // shoulders of the rounded silver as they tilt past the light.
    float side = smoothstep(.57 - spread, .57 + spread, ray.x)
               * (1. - smoothstep(.82 - spread, .82 + spread, ray.x));
    return mix(lower, upper, sky) + side * float3(.265, .29, .32) * (1. - floor);
}

// A thin clear cap sits over the fitted eye's 32 mm iris chart. Its U
// and V increase opposite to the tangent and bitangent. Trace only the
// pigment lookup into the cap. Glints remain on the tear film.
inline float2 irisProjection(float2 uv, float3 view, float3 tangent, float3 bitangent) {
    constexpr float depth = .00106 / .032;
    constexpr float ior = 1.36;
    float cap = 1. - smoothstep(.102, .303, length(uv - .5));
    float2 lateral = float2(dot(view, normalize(tangent)), dot(view, normalize(bitangent)));
    float travel = depth * cap * rsqrt(ior * ior - saturate(dot(lateral, lateral)));
    return uv + travel * lateral;
}

// Only the pigment moves. Keep the tear lake, reflections and fitted
// lid seam on the neutral chart. Limit travel so that the transition
// to the sclera remains one-to-one even at the steepest gradient.
inline float2 irisPigment(float2 uv, float2 travel) {
    float2 shift = travel * (.0023 / max(.0023, length(travel))) / .032;
    float region = 1. - smoothstep(.221, .427, length(uv - .5));
    return uv - region * shift;
}

// Reflection of an extended source on the convex tear film. Elongate
// the patch along the horizon and integrate it over the pixel footprint.
inline float tearReflection(float3 ray, float3 light) {
    float3 across = cross(float3(0, 1, 0), light);
    // Directly overhead, the horizontal component vanishes.
    across *= rsqrt(.015 + dot(across, across));
    float3 vertical = cross(light, across);
    float3 opening = normalize(light + .041 * across - .155 * vertical);
    float3 opposite = normalize(light + .331 * across - .087 * vertical);
    float3 delta = ray - opening;
    float3 broad = delta - .218 * dot(delta, across) * across;
    float main = cornealGleam(broad, float3(0), .00567);
    float edge = cornealGleam(ray, opposite, .0077);
    float sky = cornealGleam(broad, -.12 * across + .118 * vertical, .135);
    // A smaller sharp core and a much wider, dim return keep the
    // upper iris readable as the pupil passes under the window.
    return .671 * main + .031 * edge + .00353 * sky;
}

// Measure the reflection's footprint in radians so it survives a change of panorama resolution.
inline float panoramaMip(texture2d<float> sky, float diameter) {
    return log2(max(1.0, float(sky.get_width()) * diameter / (2.0 * M_PI_F)));
}

// Model a lock as fibres reflecting a cone of directions about their tangent.
// Three samples around the tangent broaden the azimuthal response.
inline float3 fibreReflection(texture2d<float> sky, sampler panorama, float3 ray, float3 strand, float roughness) {
    float levelOfDetail = panoramaMip(sky, 1.48 * roughness * roughness);
    float3 along = strand * dot(ray, strand);
    float3 radius = ray - along;
    float3 across = cross(strand, ray);
    float spread = .46 + .21 * roughness;
    float3 middle = along + radius * cos(spread);
    float3 edge = across * sin(spread);
    float3 radiance = sky.sample(panorama, dawnUV(ray), level(levelOfDetail)).rgb * .5;
    radiance += sky.sample(panorama, dawnUV(middle - edge), level(levelOfDetail)).rgb * .25;
    radiance += sky.sample(panorama, dawnUV(middle + edge), level(levelOfDetail)).rgb * .25;
    return radiance;
}

fragment void authoredCharacterDepthCoverage(
    CharacterFragmentIn in [[stage_in]], constant CharacterSurfaceUniforms& surface [[buffer(4)]],
    texture2d<float> albedo [[texture(0)]], sampler imageSampler [[sampler(0)]]
) {
    cloudCoverage(in.worldPosition, surface);
    if (surface.finish == CharacterFinish::hair || surface.hasStrandCoverage) {
        float alpha = costumeSample(surface, albedo, imageSampler, characterFootprint(in.uv)).a;
        // This pass stores a single opaque depth. A thin fibre covers only a
        // fraction of its supporting ribbon. Quantise that coverage at half,
        // keeping all fractional samples in the colour pass.
        if (surface.hasStrandCoverage && alpha < .5) discard_fragment();
        hairCoverage(surface, alpha);
    }
}

// A receiving plane has a different depth at each shadow tap. The orthographic
// key transform has perpendicular rows, so its inverse transpose is the same
// matrix with each row divided by its squared length. Use the smooth surface
// normal before adding pores, weave or strand detail.
inline float2 keyDepthGradient(float3 normal, constant ShadowUniforms& shadow) {
    float4x4 m = shadow.lightViewProjectionMatrix;
    float3x3 basis = float3x3(m[0].xyz, m[1].xyz, m[2].xyz);
    float3 squared = basis[0] * basis[0] + basis[1] * basis[1] + basis[2] * basis[2];
    float3 n = (basis * normal) / squared;
    // Convert from NDC to the map's downward V axis. This regularization
    // bounds the magnitude at 1/sqrt(.018) even on a grazing surface.
    return float2(-2., 2.) * n.xy * n.z / (n.z * n.z + .018 * dot(n.xy, n.xy));
}

// The dye follows the authored UVs, so folds carry the gold thread with them.
// Only the colour changes. Preserve the original weave, alpha and relief.
inline float3 marriageSilk(float3 base, float2 uv, float4 pigment) {
    float luminance = dot(base,float3(.2126,.7152,.0722));
    float3 silk = pigment.rgb * (.219 + .94 * sqrt(saturate(luminance)));
    if (pigment.w < .5) return silk;
    float2 grid = uv * float2(14., 21.);
    float fade = 1.-smoothstep(.142,.451,max(length(dfdx(grid)),length(dfdy(grid))));
    float2 local = fract(grid)-.5;
    float a = atan2(local.y,local.x);
    float r = length(local);
    float flower = r-.22-.081*cos(5.*a+.29);
    float border = abs(local.x)+abs(local.y)-.484;
    float stem = abs(local.x-.071*sin(6.283185*local.y));
    float d = min(abs(flower),min(abs(border),stem));
    float width = max(.0031,.71*fwidth(d));
    float braid = (1.-smoothstep(.009,.009+width,d))*fade;
    float3 goldThread = float3(.84,.374,.052)*(.641+.541*luminance);
    return mix(silk, goldThread, braid*mix(.64,.293,saturate(luminance)));
}

fragment float4 authoredCharacterFragmentShader(
    CharacterFragmentIn in [[stage_in]],
    constant LightingUniforms& lighting [[buffer(0)]],
    constant CharacterSurfaceUniforms& surface [[buffer(4)]],
    constant ShadowUniforms& shadow [[buffer(3)]], depth2d<float> shadowMap [[texture(5)]],
    constant ShadowUniforms& scenery [[buffer(5)]], depth2d<float> terrainShadow [[texture(6)]],
    texture2d<float> daylightSky [[texture(7)]],
    texture2d<float> responseMap [[texture(2)]],
    texture2d<float> detailMap [[texture(1)]],
    texture2d<float> albedoMap [[texture(0)]], sampler imageSampler [[sampler(0)]],
    constant SwordLamps& lamps [[buffer(7)]],
    constant JourneyLight& room [[buffer(8)]]) {
    float vapour = cloudCoverage(in.worldPosition, surface);
    CharacterFootprint point = characterFootprint(in.uv);
    float3 V = normalize(in.viewDirection);
    float2 wetChart = point.centre;
    if (surface.finish == CharacterFinish::eye) {
        wetChart = irisProjection(point.centre, V, in.worldTangent, in.worldBitangent);
        point.centre = irisPigment(wetChart, lighting.irisTravel);
    }
    float4 sampleColor = costumeSample(surface, albedoMap, imageSampler, point);
    float coverage;
    if (surface.hasStrandCoverage) {
        coverage = sampleColor.a * in.strandScale;
        if (coverage < 1. / 255.) discard_fragment();
    } else {
        // The opaque underskirt is already in the colour buffer. Its
        // dark gauze overlayer and the hair both carry straight alpha.
        coverage = surface.finish == CharacterFinish::cloth ? sampleColor.a : hairCoverage(surface, sampleColor.a);
    }
    float3 albedo = surface.color * sampleColor.rgb;
    if (surface.hasSkinResponse && lighting.blush > 0.) {
        // Change the diffuse absorption only. The moist highlights, pore
        // normals, occlusion and cornea remain responsive to illumination.
        albedo *= 1. + float3(.104,-.343,-.271) * (in.cheek * lighting.blush);
    }
    if (surface.ceremonialDye.w > 0.) albedo = marriageSilk(albedo, point.centre, surface.ceremonialDye);
    if (surface.finish == CharacterFinish::eye) {
        float cover = smoothstep(.026, .599, in.occlusion);
        // The white scatters through the sclera, whereas light entering
        // the limbus and iris is largely absorbed. Neither attenuates
        // the specular reflection on the outer tear film.
        float white = smoothstep(.072, .22, albedo.g);
        // The inner return lies under the tear lake. Resolve it in
        // the same optical chart on the two opposite eyes. Fade the
        // light through the conjunctiva without darkening the iris.
        float distance = (wetChart.x - .5) * sign(in.restX);
        float recess = smoothstep(.17, .41, abs(distance));
        float lake = smoothstep(.247, .358, distance) * (1. - smoothstep(.11, .29, abs(wetChart.y - .415)));
        float3 surround = mix(float3(1.), float3(.89, .83, .80), recess * cover);
        albedo *= mix(float3(.602, .522, .438), float3(.624, .687, .774), white);
        albedo *= mix(float3(1.), float3(.806, .748, .757), cover);
        albedo *= surround * mix(float3(1.), float3(.499, .307, .242), lake);
    } else if (surface.finish == CharacterFinish::skin) {
        // Separate the less yellow lower vermilion from the cheek.
        // Use the pigment ratio so the response follows lip deformation.
        float lip = 1. - smoothstep(.18, .37, albedo.g / max(.001, albedo.r));
        albedo *= mix(float3(.946, .981, 1.), float3(.937, .982, 1.22), lip);
    }
    bool tissueSurface = surface.finish == CharacterFinish::skin || surface.finish == CharacterFinish::mouth;
    // Keep the smooth outward normals across the curved silhouette of the skin.
    // Flipping an interpolated normal at a grazing angle creates isolated bright pixels.
    float3 normal = normalize(in.worldNormal.interpolate_at_center());
    float3 N = tissueSurface ? normal : faceforward(normal, -V, normal);
    float roughness = clamp(surface.roughness,.18,.95);
    float2 slopeDetail = 0.;
    if (surface.finish == CharacterFinish::chasedSilver) {
        // The hammer and polishing strokes are measured in guard metres.
        // Filter the fine stroke before a pixel spans several tool marks.
        float2 p = point.centre - float2(0., 1.55);
        float footprint = max(length(dfdx(p)), length(dfdy(p)));
        float glaze = (noise(p * 392.) - .5) * (1. - smoothstep(.00064, .0018, footprint));
        float brushed = (noise(p * float2(2650., 270.)) - .5) * (1. - smoothstep(.00012, .00047, footprint));
        float spread = dot(dfdx(N), dfdx(N)) + dot(dfdy(N), dfdy(N));
        // A world-space perturbation around the geometric normal would
        // slide as she moves. Use the skinned tangent frame instead.
        N = normalize(N + normalize(in.worldTangent) * (.036 * glaze + .021 * brushed)
                        + normalize(in.worldBitangent) * (.024 * glaze - .012 * brushed));
        roughness = min(.56, roughness + .08 * brushed + .058 * glaze + .18 * sqrt(spread));
    }
    if (surface.hasDetail != 0) {
        float3 packed = detailMap.sample(imageSampler, point.centre, point.gradients).rgb;
        float2 xy = clamp(packed.rg * 2 - 1, -.80, .80);
        slopeDetail = xy;
        float3 mapped = normalize(N * sqrt(max(.03, 1 - dot(xy, xy))) + normalize(in.worldTangent) * xy.x
                                 + normalize(in.worldBitangent) * xy.y);
        // Resolve pore normals in a close-up, but let the prefiltered
        // surface take over before subpixel pores can sparkle in motion.
        float detail = surface.hasSkinResponse ? .92 : .68;
        N = normalize(mix(N, mapped, detail));
        roughness = clamp(packed.b, .27, .82);
    }
    // Add the variance of unresolved fibres before evaluating both the
    // daylight reflection and the direct lobes. Coverage still comes from
    // the original atlas, including the roots visible between the bangs.
    float variance = surface.fibreVariance;
    if (surface.finish == CharacterFinish::hair && surface.hasDetail && variance == 0.) {
        // Dense bundles break up the reflected light. Along the temples
        // the lifted hairs cross those running back over the ears.
        float fall = smoothstep(.037, .074, abs(in.restX));
        float bed = smoothstep(.23, .91, sampleColor.a);
        // Successive strips divide over the part even before they
        // turn over the temples. The dense core integrates more fibre
        // directions than a tapered, translucent edge.
        float spread = mix(.018, .061, bed);
        float crossing = surface.isForelock ? (.0003 + .005 * fall) : mix(spread, .318, fall * fall);
        variance = crossing * (.72 + .28 * bed);
    }
    if (surface.isForelock) {
        // The layered turn into the sideburn spans several directions.
        // At grazing angles integrate the fan, without muting the thin
        // strands and their separate highlights in front of the cheek.
        float aboveEar = smoothstep(.045, .070, abs(in.restX));
        float grazing = 1. - smoothstep(.24, .90, abs(dot(normal, V)));
        variance += .163 * aboveEar * (1. - in.freeLock) * (.36 + .64 * grazing);
    }
    if (variance > 0.) roughness = sqrt(saturate(roughness * roughness + variance));
    // Use a broader reflection for the boundary between air and living skin. Preserve
    // variations in the baked roughness field, especially the vermilion and the eyelids.
    // The untextured response of the body meets the portrait along
    // the neck. Use the median curvature on that cut. Only the local
    // coefficients depend on the mask, never the lighting model.
    float meniscus = 0.;
    float translucency = 0, curvature = surface.finish == CharacterFinish::skin ? 12. / 255. : 0., poreLight = 1;
    if (surface.hasSkinResponse) {
        // At 12 mm reach a small thickness value means light can pass through.
        // The albedo already contains fold colour. Cavity only attenuates the glancing reflection.
        float4 tissue = responseMap.sample(imageSampler, point.centre, point.gradients);
        meniscus = 1. - tissue.a;
        translucency = 1 - smoothstep(.06, .92, tissue.r);
        curvature = tissue.g;
        poreLight = mix(.12, 1., smoothstep(.24, .82, tissue.b));
        // Along thin, curved folds, the light returning through the dermis
        // is warmer. Use the thickness bake, independent of the view and
        // of high-frequency surface roughness. Retain the wet reflection.
        float fold = smoothstep(.33, .79, translucency) * smoothstep(.115, .36, curvature);
        float skin = smoothstep(.26, .475, albedo.g / max(.001, albedo.r));
        albedo *= 1. - float3(.164, .218, .269) * (fold * skin);
    }
    // Mip-filtered slopes describe the irregular stratum corneum. A small
    // diffuse loss at its pits survives in shade, while their highlights
    // change sides with the light. Keep smooth, moist tissue untouched.
    float relief = 0.;
    if (surface.hasSkinResponse && surface.hasDetail) {
        float grain = saturate(5.2 * length(slopeDetail));
        relief = smoothstep(.33, .48, roughness) * poreLight;
        albedo *= 1. + relief * (.066 - .348 * grain);
        // Epidermal variation is bound to the texture, so the complexion
        // follows a turn or expression instead of sparkling in screen space.
        float variation = smoothstep(.41, .72, roughness) - .31;
        albedo *= 1. - relief * variation * float3(.091, .154, .177);
    }
    float ridgeGloss = 0;
    if (tissueSurface) {
        // In smooth, exposed patches a thin surface film narrows the
        // reflection. Keep the wider lobe in creases and at the lash line.
        float film = (1. - smoothstep(.298, .363, roughness)) * poreLight;
        film *= 1. - smoothstep(.066, .334, in.occlusion);
        // A convex, exposed ridge reflects a finite strip of the key.
        // Use the baked oil and curvature fields; leave cavities matte.
        ridgeGloss = (1. - smoothstep(.303, .402, roughness)) * smoothstep(.035, .176, curvature);
        ridgeGloss *= poreLight * (1. - smoothstep(.082, .39, in.occlusion));
        // Avoid a second, white specular edge on pigmented lip tissue.
        ridgeGloss *= smoothstep(.28, .53, albedo.g / max(.001, albedo.r));
        roughness = min(.92, roughness + mix(.063, .105, smoothstep(.30, .52, roughness)) - .065 * film);
        // The normal can turn through a large angle within a single pixel
        // at a rolled eyelid or the rim of a nostril. Integrate the spread
        // of the smooth normal into the GGX slope variance before lighting.
        float variance = min(.115, normalSpread(in.worldNormal) / 6.);
        float slope = roughness * roughness;
        roughness = sqrt(sqrt(slope * slope + variance));
    }
    float horizon = surface.finish == CharacterFinish::skin ? skinHorizon(in.occlusion, dot(normal, V)) : 1.;
    float dielectricF0 = tissueSurface ? .021 : (surface.finish == CharacterFinish::eye ? .025 : .035);
    float3 F0 = mix(float3(dielectricF0), albedo, surface.metallic);
    bool cloth = surface.finish == CharacterFinish::cloth;
    float silk = cloth && surface.hasDetail ? 1. - smoothstep(.55, .69, roughness) : 0.;
    // Use the smooth normal of the fold for transmitted light. The perturbed
    // weave normal still determines the narrow reflection from each fibre.
    float silkEdge = silk * (1. - smoothstep(.13, .64, abs(dot(normal, V))));
    bool lock = surface.finish == CharacterFinish::hair && surface.hasDetail;
    // The pigment swatch represents one fibre. Short paths through the outer
    // layers of a lock are still attenuated by the neighbouring shafts.
    float dye = albedo.g;
    if (lock) {
        // Light travels through fewer layers of pigment at an open tip.
        float core = smoothstep(.17, .96, sampleColor.a);
        albedo *= mix(float3(.80, .73, .704), float3(.224, .212, .23), core);
    }
    float3 color = albedo * float3(.27,.29,.32) * (1. - surface.metallic);
    if (surface.finish == CharacterFinish::skin) {
        // A warm return from below the chin gives way to the cooler
        // hemisphere above. Use the broad facial planes for sky exposure.
        float up = smoothstep(-.69, .73, normal.y);
        color = albedo * mix(float3(.224, .202, .207), float3(.359, .378, .416), up);
    } else if (cloth) {
        // Hemispherical fill softens the outer folds but leaves room for
        // the deeper shadows on the turned underside of the sleeve.
        float up = smoothstep(-.74, .87, N.y);
        float3 bounced = float3(.081, .067, .056) + .172 * silkEdge;
        color = albedo * mix(bounced, float3(.259, .273, .303), up);
    }
    // Detail atlases run along V. Individual filaments store their direction directly.
    float3 strand = float3(0);
    float filamentGain = 1.0;
    float fibreGlint = 0.;
    // Coarse, matte lashes absorb most of the backlight. Long, smooth
    // flyaways scatter it along the length of the fibre.
    float hairSilk = surface.hasStrandCoverage ? 1. - smoothstep(.52, .65, surface.roughness) : 0.;
    if (surface.finish == CharacterFinish::hair) {
        strand = normalize(surface.hasDetail ? in.worldBitangent : in.worldTangent);
        if (lock) {
            // Follow the twist baked along each combed strip. Preserve the
            // lengthwise tangent where neighbouring fibres filter together.
            float3 twist = strand - N * dot(strand, N);
            strand = normalize(mix(strand, twist, .78));
            // Across the comb, compare a fibre with the mean of its two
            // neighbours. The same gradients suppress this glint once a
            // projected filament is smaller than the pixel footprint.
            // Compare neighbouring filtered bundles. Two fixed texels
            // sample the same footprint when the comb recedes, removing
            // the bright gaps a second time after mip filtering.
            float strideU = clamp(point.acrossFibres * albedoMap.get_width(), 2., 4.);
            float2 stepU = float2(strideU / albedoMap.get_width(), 0.);
            float nearDye = .5 * (albedoMap.sample(imageSampler, point.centre - stepU, point.gradients).g
                               + albedoMap.sample(imageSampler, point.centre + stepU, point.gradients).g);
            fibreGlint = clamp((sampleColor.g - nearDye) / max(.004, nearDye), -.66, 1.8);
        }
        // The light and dark lines in the groom are aligned with the fibres.
        // Preserve that pattern through both the direct and panoramic highlights.
        constexpr float dyedHair = .0078; // linear green reference for the dark hair swatches
        filamentGain = lock ? clamp(.081 + .58 * (dye / dyedHair), .16, 1.9) : .36;
        // Optical coverage and the tilt of the individual shafts vary
        // across a curl. Avoid a solid band glinting across its cut edge.
        if (lock) {
            // A grazing highlight follows the varying inclination of the
            // fibres. The tilt filters out with the underlying optical atlas.
            float roll = dot(slopeDetail, float2(.38, .31));
            strand = normalize(strand + roll * N);
            float fill = smoothstep(.08, .68, sampleColor.a);
            // Break up the continuous highlight along the silhouette of
            // a ribbon. Its ends transmit the key, the deep roots receive
            // only the light that penetrates the overlying lengths.
            float exposed = 1. - smoothstep(.07, .58, in.occlusion);
            float variation = fibreGlint / (1. + abs(fibreGlint));
            // A projected wisp can cover only a fraction of a sample.
            // Attenuate the local contrast as its footprint broadens.
            float footprint = point.acrossFibres * albedoMap.get_width();
            float grain = 1. - smoothstep(1., 6., footprint);
            float temple = smoothstep(.048, .075, abs(in.restX)) * (1. - in.freeLock);
            float peak = mix(2.48, 2.02, temple);
            float strength = surface.isForelock ? mix(.38, 1.31, grain) : mix(1.41, peak, grain);
            filamentGain *= mix(.45, .96, fill) * mix(.65, 1., exposed) * (1. + strength * variation);
        }
        if (surface.hasStrandCoverage) {
            float unshadowed = 1. - smoothstep(.038, .44, in.occlusion);
            filamentGain *= .21 + .79 * hairSilk * unshadowed;
        }
        if (lock) color *= 1. + .43 * fibreGlint;
    }
    if (scenery.strength > 0) {
        // Open sky and the warmer road contribute separately in the shadow of an eave.
        float skyWeight = smoothstep(-.8,.84,N.y);
        color = albedo * mix(float3(.13,.114,.096),float3(.39,.46,.52),skyWeight) * (1. - surface.metallic);
        if (surface.finish == CharacterFinish::skin) {
            // The broad sky and ground irradiance diffuse through the dermis
            // before emerging. A steep gradient on the pore normal would
            // repeat the shadow beneath both the lid and the cheek.
            float dome = smoothstep(-.95, .92, normal.y);
            color = albedo * mix(float3(.396, .336, .323), float3(.553, .606, .659), dome);
        } else if (surface.finish == CharacterFinish::eye) {
            float bounce = smoothstep(-.92, .71, N.y);
            color += albedo * mix(float3(.103, .084, .089), float3(.187, .179, .173), bounce);
        }
        float3 ray = reflect(-V,N);
        constexpr sampler env(s_address::repeat, t_address::clamp_to_edge, filter::linear, mip_filter::linear);
        float3 reflection;
        if (surface.finish == CharacterFinish::hair) {
            float axial = dot(V, strand);
            float sideways = 1.0 - saturate(axial * axial);
            reflection = fibreReflection(daylightSky, env, ray, strand, roughness)
                       * (filamentGain * (.67 + .70 * sideways));
        } else if (surface.finish == CharacterFinish::eye) {
            // The broad skylight should not draw a sharp horizon through the pupil.
            // The smaller moving glint below is filtered independently.
            float lod = panoramaMip(daylightSky, 5.2 * roughness * roughness);
            reflection = daylightSky.sample(env, dawnUV(ray), level(lod)).rgb;
        } else {
            reflection = daylightSky.sample(env, dawnUV(ray), level(roughness * 6)).rgb;
        }
        if (surface.finish == CharacterFinish::chasedSilver) {
            float3 ring = silverReflection(responseMap, env, surface.reflectionProbe, in.worldPosition,
                                            ray, roughness, reflection);
            // The broad return from a satin finish mixes the open sky
            // into the sharper image of the dark stands and ochre floor.
            float3 dome = daylightSky.sample(env, dawnUV(normalize(float3(N.x, .78, N.z))), level(4.)).rgb;
            float luminance = dot(ring, float3(.2126, .7152, .0722));
            float3 cool = mix(float3(luminance), ring, .31);
            reflection = 1.43 * cool + .41 * dome;
        }
        float nv = saturate(dot(N, V));
        if (tissueSurface) {
            // Average the grazing response over the rough dielectric surface. Attenuate
            // the sky in creases and inside the nostrils just like direct illumination.
            float width = roughness * roughness;
            nv = sqrt(mix(nv * nv, 1.0, width * width));
            reflection *= poreLight * horizon;
        }
        float reflected = surface.finish == CharacterFinish::chasedSilver ? 1.06 : .68 - .42 * roughness;
        color += reflection * fresnelSchlick3D(nv, F0) * reflected;
        if (surface.finish == CharacterFinish::eye) {
            // The open sky over the path moves across the cornea as the head turns.
            float3 opening = normalize(float3(-.37, .365, -.86));
            float patch = cornealGleam(ray, opening, .026);
            color += reflection * (.032 * smoothstep(.04, .48, ray.y) + 2.46 * patch);
        }
    }
    if (scenery.strength <= 0 && (surface.metallic > .5 || surface.finish == CharacterFinish::eye)) {
        // A broad opening above the lids. Reduce the room's return in
        // the eye socket and keep the window edge off the pupil.
        bool eye = surface.finish == CharacterFinish::eye;
        float3 room = coveredSurround(reflect(-V, N), eye ? .486 : roughness);
        if (eye) room *= .164;
        color += room * fresnelSchlick3D(saturate(dot(N, V)), F0);
    }
    // Grazing directions return a broad, low-contrast glint from fine facial hair.
    // Use the geometric normal, so the halo cannot split into tiny highlights at each pore.
    if (surface.finish == CharacterFinish::skin) {
        float facing = saturate(dot(normal, V));
        float spread = 1. - smoothstep(.20, .95, facing);
        float sky = smoothstep(-.66, .72, normal.y);
        float strength = (.031 + .045 * sky) * spread * poreLight * horizon;
        color += strength * sqrt(albedo) * float3(1., .953, .916);
    }
    // The cloth and skin keep their local creases as the body moves. Cast shadows from
    // the primary light still follow the actual pose in the light-space depth pass.
    float openSky = 1.0 - .81 * saturate(in.occlusion);
    if (surface.finish == CharacterFinish::eye) {
        // A translucent sclera also receives light scattered by the lids.
        // Keep that return diffuse so the tear-film reflection can move over it.
        // The exposed white returns more light through multiple scattering.
        // Keep the darker limbus and recessed iris in the shadow of the lid.
        float scatter = smoothstep(.055, .25, sampleColor.g);
        openSky = mix(openSky, 1., .285 + .147 * scatter);
        // Keep the lower iris luminous without turning the opaque
        // sclera into a bright outline at the edge of the cornea.
        color += albedo * (float3(.326, .253, .226) + float3(.054, .136, .149) * scatter);
    }
    if (surface.finish == CharacterFinish::skin) {
        // At a folded lid and beneath the fringe the local sky aperture
        // restricts both the incident fill and the diffuse return. Keep
        // the directional shadow and the separate warm bounce independent.
        color *= mix(.59, 1., openSky);
        // In the recess behind the lashes very little diffuse sky is
        // visible. Preserve the moist rim by shading only the base.
        color *= 1. - .41 * (1. - poreLight) * smoothstep(.04, .32, in.occlusion);
    }
    color *= openSky;
    if (surface.hasSkinResponse) {
        color += albedo * skinFoldBounce(in.occlusion, poreLight);
        // Close folds have a very short illuminated edge. Modulate its
        // return by exposed tissue, so a recessed lid does not acquire a
        // continuous contour as the normal rotates across the tear film.
        float rimExposure = mix(.32, 1., smoothstep(.24, .71, openSky));
        color += sqrt(albedo) * rimExposure * skinRimScatter(in.occlusion, poreLight, curvature, dot(normal, V));
    }
    for (int i=0;i<lighting.activeLightCount && i<MAX_LIGHTS;i++) {
        Light light = lighting.lights[i];
        float3 L = normalize(light.type==0 ? light.position : light.position-in.worldPosition);
        float3 H = normalize(V+L);
        float nl = max(dot(N,L),0.0), nv = max(dot(N,V),.001);
        float3 F = fresnelSchlick3D(max(dot(H,V),0.0),F0);
        float D = distributionGGX3D(N,H,roughness);
        if (silk > 0.) D = mix(D, satinDistribution(N, H, in.worldTangent, roughness), silk);
        float G = geometrySmith3D(N,V,L,roughness);
        float3 specular = D*G*F/max(4*nl*nv,.001);
        float incidence = nl;
        float3 transmitted = 0.;
        if (surface.finish == CharacterFinish::hair) {
            float lightOnComb = smoothstep(.25, .95, nl);
            float3 gloss = mix(float3(.81, .79, .81), float3(1.026, .987, .983), lightOnComb);
            float3 lobe = combHighlight(strand, H, roughness);
            // The cross-section contains many cylindrical fibres. Its projected
            // width stays finite where the underlying ribbon turns edge-on.
            float alignment = dot(strand, L);
            float width = sqrt(saturate(1. - alignment * alignment));
            incidence = mix(.61 * width, nl, .31);
            float side = smoothstep(.18, .92, 1. - dot(V, L));
            float edge = 1. - smoothstep(.24, .89, nv);
            float rim = .78 + 1.49 * side * edge;
            // Concentrate the reflection on the lit side of each bundle.
            // Fibres on the far side scatter a dimmer, broader return.
            float axis = dot(strand, H);
            float cylinder = sqrt(saturate(1. - axis * axis));
            // The dense core follows the broader head plane. Only the
            // sparse fringe exposes the complete cylindrical section.
            float falloff = 1. - smoothstep(.18, .87, sampleColor.a);
            float facing = smoothstep(.44, .986, mix(dot(N, H), cylinder, .14 + .23 * falloff));
            float highlight = mix(.159, 1.96, facing) * (.29 + 1.17 * side);
            specular = .036 * specular * nl + filamentGain * gloss * lobe * rim * highlight;
            // Thin off-axis fibres transmit the warm backlight. The crown
            // and the overlapping cores retain the darker reflected colour.
            float fringe = 1. - smoothstep(.26, .94, sampleColor.a);
            float forward = smoothstep(.08, .81, -dot(V, L));
            float isolated = surface.hasStrandCoverage ? 1. : .016 * edge;
            float transmission = forward * fringe * width * isolated;
            // A lit wisp beyond the dense cap receives the full side light.
            // Lashes are shorter and more occluded than the outer hair.
            float wisp = 1. - smoothstep(.03, .47, in.occlusion);
            float edgeLight = wisp * side * width * smoothstep(.14, .55, -dot(V,L));
            // Through the feathered gaps in a combed lock the key reaches
            // individual fibres. Dense backing and eyebrows stay shaded.
            float openFringe = lock ? fringe * (1. - smoothstep(.53, .65, surface.roughness)) : 0.;
            // Backlit tips catch the colour of the actual key. The dye
            // already absorbs blue on the way through a lock.
            float through = openFringe * width * wisp * smoothstep(.36, .91, side);
            // Light entering from the side returns through a wider cone
            // than surface reflection. Weight it by the atlas' fibre
            // density and the cosine of the comb, including the bend.
            float sideEntry = smoothstep(.12, .71, -dot(V,L)) * smoothstep(-.53, .26, dot(normal,L));
            float shaft = lock ? smoothstep(.0012, .009, sampleColor.g) : 0.;
            // Adjacent shafts attenuate this path through a filled
            // ribbon. At the tips the narrower gleam stays visible.
            float escape = mix(.27, 1., fringe);
            float polish = 1. - smoothstep(.34, .72, roughness);
            float internal = sideEntry * width * width * shaft * wisp * escape * (.56 + .44 * polish);
            specular += float3(.068, .055, .048) * internal;
            if (surface.isForelock) {
                // The bend of the comb presents a thin cross section to
                // raking light. As the bundle separates, scattered light
                // escapes between neighbouring shafts before the fine tips.
                float exposed = smoothstep(.025, .145, point.centre.y)
                              * (1. - smoothstep(.34, .62, point.centre.y));
                // A side light can pass through a fibre even when the
                // card normal looks away. Only the projected shaft width
                // enters that path. Do not apply the ribbon cosine twice.
                float entry = smoothstep(-.76, .21, dot(normal, L));
                float across = mix(.1 * nl, entry, side);
                float dyeResponse = .11 + filamentGain * (.63 + .26 * filamentGain);
                // A lock presents an absorbing centre and an array of
                // lighter ends at the sides. Resolve the broad section
                // of a bundle even when the fine tips are subpixel.
                float crossSection = abs(2. * fract(8. * point.centre.x) - 1.);
                float edgeDensity = smoothstep(.20, .83, crossSection);
                float fibres = mix(.15, 1., fringe) * dyeResponse
                             * mix(.51, 1.65, edgeDensity);
                // At grazing angles the path through the comb lengthens.
                float escapeView = smoothstep(.19, .84, nv);
                float scatter = width * width * across * exposed * fibres * escapeView;
                transmitted = float3(.068, .066, .065) * scatter * (.56 + .71 * polish);
                // Light can reach the short, less densely pigmented hair
                // beneath a part. Only the unoccluded portion of the
                // backing is visible through the overlapping front locks.
                float lining = (1. - in.freeLock) * (1. - smoothstep(.030, .049, abs(in.restX)))
                             * smoothstep(.13, .23, point.centre.y)
                             * (1. - smoothstep(.39, .64, point.centre.y));
                float diffuseFibre = width * across * escapeView * (.52 + .48 * shaft);
                transmitted += float3(.062, .061, .059) * lining * diffuseFibre;
            }
            // A partially filled bundle admits warm side light. The long
            // transmitted path absorbs blue first. A dense crown stays dark.
            specular += float3(.029, .025, .022) * through * min(1., filamentGain);
            specular += float3(.063, .057, .053) * (transmission + .23 * edgeLight) * hairSilk;
        } else if (cloth) {
            float sheen = charlieD(roughness, saturate(dot(N, H)));
            float gloss = .45 + .304 * silk * (1. - smoothstep(.41, .68, roughness));
            float grazing = 1. - smoothstep(.23, .89, nv);
            specular = gloss * specular + ((.054 + .126 * grazing * silk) * sheen) * sqrt(albedo);
        } else if (surface.finish == CharacterFinish::eye) {
            float3 ray = reflect(-V, N);
            float alignment = saturate(dot(ray, L));
            float patch = i == 0 ? 1.81 * tearReflection(ray, L) : .061 * cornealGleam(ray, L, .013);
            specular = specular * (i == 0 ? .031 : .032)
                     + float3(.951, .952, .987) * (patch + .0065 * pow(alignment, 10.));
        }
        float diffuse = incidence;
        if (cloth) {
            // A thin, turned edge receives light from both sides of the weave.
            diffuse += .289 * silkEdge * saturate(dot(-N, L));
        }
        if (tissueSurface) {
            float grazing = pow(1-saturate(dot(N,V)),2.0);
            float wrap = .139 + .189 * curvature + .052 * translucency;
            // Fine pores break the surface reflection. Light travelling
            // through tissue instead follows the smoother underlying form.
            float cosine = mix(dot(N, L), dot(normal, L), .43 * relief);
            diffuse = surface.finish == CharacterFinish::skin
                ? wrappedSkinDiffuse(cosine, wrap) : max((cosine + wrap) / (1. + wrap), 0.);
            float back = saturate(.5 + .5 * dot(-N,L));
            float3 transmission = float3(.032,.019,.014) * grazing * back * poreLight * horizon;
            if (surface.finish == CharacterFinish::skin) {
                transmission += skinBackscatter(dot(normal, L), translucency, curvature,
                                                poreLight * openSky, dot(normal, V));
                float edge = grazing * (1. - nv);
                specular += edge * (.082 + .066 * curvature) * float3(1., .94, .89);
                if (i == 0 && ridgeGloss > 0.) {
                    // The soft shoulder travels with the source. Using the
                    // geometric normal keeps individual pores out of the glint.
                    float alignment = saturate(dot(normal, H));
                    // The broad lobe follows cartilage. Microrelief breaks up
                    // only the narrow reflection on the surface film.
                    float film = saturate(dot(N, H));
                    float lobe = .038 * pow(alignment, 36.) + .391 * pow(film, 158.);
                    specular += float3(1.,.962,.913) * (ridgeGloss * lobe);
                }
            }
            specular *= poreLight;
            color += albedo * transmission * light.color * light.intensity;
            if (surface.finish == CharacterFinish::skin) {
                // Light traversing the thin tissue has already been integrated
                // into the wrap. Attenuate the direct beam on the back side.
                float tissueEdge = (1. - smoothstep(.05, .83, dot(normal, L))) * poreLight;
                diffuse *= .912 - tissueEdge * (.19 + .19 * translucency);
                // The walls on either side of a narrow fold block the
                // specular return most strongly at a grazing angle.
                // Dry planes scatter the reflected beam, in contrast to
                // the narrow oily ridge on the tip and the moist lip.
                float oil = 1. - smoothstep(.362, .62, roughness);
                // A small glancing return remains on the dry cheek, while the
                // thin film still catches the key on the nose and lower lip.
                float sheen = mix(.322, .644, oil);
                specular *= (sheen + .146 * curvature) * horizon;
                // A second shallow film catches only the exposed planes.
                // The diffuse lobe retains the softer geometric orientation.
                float gleam = pow(saturate(dot(N, H)), 94.);
                specular += float3(.022, .019, .017) * (gleam * relief * horizon * openSky * oil);
                if (meniscus > 0.) {
                    // The tear film spanning the lower margin smooths
                    // out the pore slopes. Keep the broader reflection
                    // of the sky separate from the small light source.
                    float3 filmNormal = normalize(mix(normal, N, .32));
                    float alignment = saturate(dot(filmNormal, H));
                    float reflection = .092 * pow(alignment, 13.) + .482 * pow(alignment, 124.);
                    specular += reflection * meniscus * horizon;
                }
            }
        }
        // On the face a tight box filter reproduces the hard contour of
        // individual hair cards. With a bilinear comparison at ±4/3 texel
        // the two outer taps each split 2:1. At texel centres this gives
        // the weights 1,2,3,2,1 of a five-texel tent in each direction.
        constexpr float keySpacing = 4. / 3.;
        float visibility = i == 0 && light.type == 0 && shadow.strength > 0.0
            ? computeShadowFactor(in.worldPosition, shadow, shadowMap, keyDepthGradient(normal, shadow), keySpacing) : 1.0;
        if (tissueSurface) {
            // The wrapped part of the diffuse lobe reaches around the terminator from
            // nearby skin. Test cast shadows against its direct component only.
            visibility = mix(1., visibility, smoothstep(.018, .315, nl));
            if (surface.finish == CharacterFinish::skin && i == 0) {
                float graze = 1. - smoothstep(.15, .83, nv);
                // At grazing angles an overhanging lock can obstruct
                // both the incoming light and its reflection in the skin.
                visibility *= mix(1., openSky * openSky, .124 + .861 * graze);
                specular *= mix(1., openSky, graze);
            }
        }
        if (i == 0 && scenery.strength > 0) visibility *= computeShadowFactor(in.worldPosition + N*.018, scenery, terrainShadow);
        if (i == 0 && lighting.courtLight > 0) {
            visibility *= mix(.38, 1., pineGap(in.worldPosition,L));
        }
        if (i > 0) visibility *= openSky;
        color += ((1-F)*(1-surface.metallic)*albedo*diffuse/PI_3D + specular*incidence + transmitted)
            *light.color*light.intensity*visibility;
    }
    // Carry the scene's local radiance into the separately composited body.
    // Projected normals and exposure match the room. A soft shoulder on the
    // scattered component retains the weave right next to a lantern.
    if (room.glow.w > 0. || room.beamSource.w > 0. || room.impactLight.w > 0.) {
        float3 bounce = journeyBounce(in.worldPosition, N, V, roughness, room);
        float3 response = mix(albedo, F0, surface.metallic);
        float3 spread = response * openSky / PI_3D;
        color += spread * bounce / (1. + .27 * bounce);
    }
    // The world is rendered into an SDR target; keep the portrait's skin and
    // white silk inside that range while preserving moving geometric highlights.
    if (lighting.courtLight > 0) {
        float3 sun = normalize(lighting.lights[0].position);
        float3 transmission = mix(float3(.72,.84,1.04), float3(1,.92,.84), saturate(N.y));
        color *= transmission;
        // Light scatters forward at the open edge of the hair and silk.
        float edge = pow(1. - saturate(dot(N,V)), 3.0);
        float back = saturate(.26 + .74 * dot(-V,sun));
        float warm = edge * back * openSky * (.32 + .68*pineGap(in.worldPosition,sun));
        if (cloth || surface.finish == CharacterFinish::hair) {
            color += float3(1.,.61,.30) * warm * (.17 + .52*sqrt(albedo.g));
        }
    }
    if (lighting.awakening > 0.) {
        // The dust rises from below. Transmit its light at the thin edges
        // of the silk and hair, keeping the centre of the face readable.
        float rim = pow(1. - saturate(dot(normal, V)), 2.47);
        float underside = saturate(.38 - .62 * normal.y);
        float thin = (cloth || surface.finish == CharacterFinish::hair) ? 1. : .37;
        float bounce = .151 * underside + thin * rim * (.179 + .276 * underside);
        color += lighting.awakening * float3(1., .602, .221) * bounce *
                 (.17 + .83 * openSky) * (.44 + .561 * albedo);
    }
    color += swordIncident(in.worldPosition,N,lamps) * (albedo*.72+float3(.055));
    // The opening of the lips is much narrower than the shadow filter. Only light
    // scattered through the surrounding tissue reaches the most enclosed surfaces.
    if (surface.finish == CharacterFinish::mouth) {
        float enclosure = saturate(in.occlusion);
        float facing = smoothstep(.02, .88, dot(normal, V));
        // The fitted incisors sit behind the lip roll. The crowns see a
        // narrow window of light while their sides face the inner cheek.
        float admission = smoothstep(.054, .252, 1. - enclosure);
        float3 bounce = mix(float3(.041, .009, .011), float3(.953, .726, .648), admission);
        float3 returnLight = albedo * bounce * (.33 + .67 * facing);
        color = mix(color, color * float3(.62, .29, .226) + returnLight, enclosure);
    }
    // As the cloud takes her, all of what is left pales toward the grey-blue of the cloud around her, and the fringe
    // of every hole turns to bright mist.
    color = mix(color, float3(.74,.84,.90), .55*surface.cloudDissolve);
    color = mix(color, float3(1.25,1.40,1.50), vapour*.80);
    color = color/(1+color*.35);
    if (cloth || tissueSurface) {
        // Preserve the roll of white silk and the narrower wet highlights on
        // skin. Join the SDR shoulder with continuous slope at the threshold.
        float threshold = cloth ? .745 : .80;
        float3 peak = max(color - threshold, 0.);
        color -= peak * peak / ((1. - threshold) + peak);
    }
    return float4(pow(max(color,0.0),float3(1.0/2.2)),coverage);
}

/// 皮肤/身体顶点着色器 (带骨骼蒙皮)
vertex CharacterVertexOut skinVertexShader(
    CharacterVertexIn in [[stage_in]],
    constant CharacterUniforms& uniforms [[buffer(1)]],
    constant BoneMatrices& bones [[buffer(2)]]
) {
    CharacterVertexOut out;

    // Procedural meshes are currently authored directly in model space. Until
    // bind/rest-pose matrices exist, applying animated bones distorts absolute
    // vertex positions around the origin. Keep this path rigid and let the
    // model matrix drive world placement; animation can be re-enabled once bind
    // poses are part of the mesh contract.
    float4 skinnedPosition = float4(in.position, 1.0);
    float4 worldPosition = uniforms.modelMatrix * skinnedPosition;
    
    out.position = uniforms.viewProjectionMatrix * worldPosition;
    out.worldPosition = worldPosition.xyz;
    
    out.worldNormal = normalize(uniforms.normalMatrix * in.normal);

    out.worldTangent = normalize(uniforms.normalMatrix * in.tangent.xyz);
    out.worldBitangent = cross(out.worldNormal, out.worldTangent) * in.tangent.w;
    
    out.uv = in.uv;
    out.viewDirection = normalize(uniforms.cameraPosition - worldPosition.xyz);
    out.occlusion = 0;
    out.strandScale = 1;
    out.restX = in.position.x;
    out.cheek = 0.;
    out.freeLock = 0.;
    
    return out;
}

/// 头发顶点着色器
vertex HairVertexOut hairVertexShader(
    HairVertexIn in [[stage_in]],
    constant CharacterUniforms& uniforms [[buffer(1)]]
) {
    HairVertexOut out;
    
    float4 worldPosition = uniforms.modelMatrix * float4(in.position, 1.0);
    out.position = uniforms.viewProjectionMatrix * worldPosition;
    out.worldPosition = worldPosition.xyz;
    
    out.hairDirection = normalize((uniforms.modelMatrix * float4(in.direction, 0.0)).xyz);
    
    out.uv = in.uv;
    out.viewDirection = normalize(uniforms.cameraPosition - worldPosition.xyz);
    out.strandFactor = float(in.strandId) / 500.0;
    
    return out;
}

/// 衣物顶点着色器
vertex ClothVertexOut clothVertexShader(
    ClothVertexIn in [[stage_in]],
    constant CharacterUniforms& uniforms [[buffer(1)]]
) {
    ClothVertexOut out;
    
    float4 worldPosition = uniforms.modelMatrix * float4(in.position, 1.0);
    out.position = uniforms.viewProjectionMatrix * worldPosition;
    out.worldPosition = worldPosition.xyz;
    
    out.worldNormal = normalize(uniforms.normalMatrix * in.normal);
    
    out.uv = in.uv;
    out.viewDirection = normalize(uniforms.cameraPosition - worldPosition.xyz);
    out.layerFactor = float(in.layer);
    
    return out;
}

// MARK: - 3D Fragment Shaders

/// 皮肤片段着色器 (SSS)
fragment float4 skinFragmentShader(
    CharacterVertexOut in [[stage_in]],
    constant LightingUniforms& lighting [[buffer(0)]],
    constant MaterialUniforms* materials [[buffer(1)]],
    constant int& materialIndex [[buffer(2)]],
    constant ShadowUniforms& shadow [[buffer(3)]],
    depth2d<float> shadowMap [[texture(5)]]
) {
    int idx = min(max(materialIndex, 0), 5);
    MaterialUniforms material = materials[idx];
    float3 N = normalize(in.worldNormal);
    float3 V = normalize(in.viewDirection);
    
    float3 finalColor = float3(0.0);
    
    for (int i = 0; i < lighting.activeLightCount && i < MAX_LIGHTS; i++) {
        Light light = lighting.lights[i];
        
        float3 L;
        float attenuation = 1.0;
        
        if (light.type == 0) {
            L = normalize(light.position);
        } else {
            float3 toLight = light.position - in.worldPosition;
            float dist = length(toLight);
            L = toLight / dist;
            attenuation = saturate(1.0 - dist / light.radius);
            attenuation *= attenuation;
        }
        
        // Shadow only for directional light (cheap & stable for now)
        float shadowFactor = 1.0;
        if (light.type == 0) {
            shadowFactor = computeShadowFactor(in.worldPosition, shadow, shadowMap);
        }
        float3 brdf = skinBRDF(N, V, L, material);
        finalColor += brdf * light.color * light.intensity * attenuation * shadowFactor;
    }
    
    if (materialIndex == 0) {
        float2 uv = in.uv;
        float eyeMask = smoothstep(0.014, 0.000, abs(uv.y - 0.44)) *
                        (smoothstep(0.018, 0.000, abs(uv.x - 0.215)) +
                         smoothstep(0.018, 0.000, abs(uv.x - 0.285)));
        float browMask = smoothstep(0.012, 0.000, abs(uv.y - 0.39)) *
                         (smoothstep(0.040, 0.000, abs(uv.x - 0.215)) +
                          smoothstep(0.040, 0.000, abs(uv.x - 0.285)));
        float lipMask = smoothstep(0.018, 0.000, abs(uv.y - 0.58)) *
                        smoothstep(0.060, 0.000, abs(uv.x - 0.25));
        finalColor = mix(finalColor, float3(0.035, 0.022, 0.018), saturate(eyeMask + browMask) * 0.85);
        finalColor = mix(finalColor, float3(0.62, 0.20, 0.18), lipMask * 0.45);
    }

    finalColor += material.albedo * lighting.ambientColor * material.ao;
    finalColor += calculateRimLight(N, V, lighting.rimLightDirection, 
                                    lighting.rimLightIntensity, float3(0.8, 0.9, 1.0));
    finalColor += material.emissive;
    
    return float4(finalColor, 1.0);
}

/// 头发片段着色器 (Kajiya-Kay)
fragment float4 hairFragmentShader(
    HairVertexOut in [[stage_in]],
    constant LightingUniforms& lighting [[buffer(0)]],
    constant MaterialUniforms* materials [[buffer(1)]],
    constant int& materialIndex [[buffer(2)]],
    constant ShadowUniforms& shadow [[buffer(3)]],
    depth2d<float> shadowMap [[texture(5)]]
) {
    int idx = min(max(materialIndex, 0), 5);
    MaterialUniforms material = materials[idx];
    float3 T = normalize(in.hairDirection);
    float3 V = normalize(in.viewDirection);
    
    float3 N = normalize(V - T * dot(V, T));
    
    float3 finalColor = float3(0.0);
    
    for (int i = 0; i < lighting.activeLightCount && i < MAX_LIGHTS; i++) {
        Light light = lighting.lights[i];
        
        float3 L;
        float attenuation = 1.0;
        
        if (light.type == 0) {
            L = normalize(light.position);
        } else {
            float3 toLight = light.position - in.worldPosition;
            float dist = length(toLight);
            L = toLight / dist;
            attenuation = saturate(1.0 - dist / light.radius);
            attenuation *= attenuation;
        }
        
        float shadowFactor = 1.0;
        if (light.type == 0) {
            shadowFactor = computeShadowFactor(in.worldPosition, shadow, shadowMap);
        }
        float3 brdf = hairBRDF(T, V, L, material);
        finalColor += brdf * light.color * light.intensity * attenuation * shadowFactor;
    }
    
    finalColor += material.albedo * lighting.ambientColor * 0.3;
    finalColor += calculateRimLight(N, V, lighting.rimLightDirection, 
                                    lighting.rimLightIntensity * 0.5, float3(0.9, 0.85, 0.8));
    
    float strandVariation = 0.9 + in.strandFactor * 0.2;
    finalColor *= strandVariation;
    
    return float4(finalColor, 1.0);
}

/// 衣物片段着色器 (Cloth Sheen)
fragment float4 clothFragmentShader(
    ClothVertexOut in [[stage_in]],
    constant LightingUniforms& lighting [[buffer(0)]],
    constant MaterialUniforms* materials [[buffer(1)]],
    constant int& materialIndex [[buffer(2)]],
    constant ShadowUniforms& shadow [[buffer(3)]],
    depth2d<float> shadowMap [[texture(5)]]
) {
    int idx = min(max(materialIndex, 0), 5);
    MaterialUniforms material = materials[idx];
    if (materialIndex == 4 && in.uv.y > 0.55) {
        material.albedo = mix(float3(0.015, 0.014, 0.016), float3(0.02, 0.09, 0.10), smoothstep(0.42, 0.58, abs(in.uv.x - 0.5)));
        material.roughness = max(material.roughness, 0.72);
    }
    if (abs(in.uv.x - 0.5) < 0.045 && in.uv.y > 0.36) {
        material.albedo = float3(0.02, 0.63, 0.70);
        material.emissive += float3(0.0, 0.025, 0.035);
    }
    float3 N = normalize(in.worldNormal);
    float3 V = normalize(in.viewDirection);
    
    float3 finalColor = float3(0.0);
    
    for (int i = 0; i < lighting.activeLightCount && i < MAX_LIGHTS; i++) {
        Light light = lighting.lights[i];
        
        float3 L;
        float attenuation = 1.0;
        
        if (light.type == 0) {
            L = normalize(light.position);
        } else {
            float3 toLight = light.position - in.worldPosition;
            float dist = length(toLight);
            L = toLight / dist;
            attenuation = saturate(1.0 - dist / light.radius);
            attenuation *= attenuation;
        }
        
        float shadowFactor = 1.0;
        if (light.type == 0) {
            shadowFactor = computeShadowFactor(in.worldPosition, shadow, shadowMap);
        }
        float3 brdf = clothBRDF(N, V, L, material);
        finalColor += brdf * light.color * light.intensity * attenuation * shadowFactor;
    }
    
    finalColor += material.albedo * lighting.ambientColor * material.ao;
    
    float rimBoost = 1.0 + in.layerFactor * 0.3;
    finalColor += calculateRimLight(N, V, lighting.rimLightDirection, 
                                    lighting.rimLightIntensity * rimBoost, float3(1.0, 0.95, 0.9));
    
    return float4(finalColor, 1.0);
}

/// 饰品片段着色器 (金属/玉石 PBR)
fragment float4 ornamentFragmentShader(
    CharacterVertexOut in [[stage_in]],
    constant LightingUniforms& lighting [[buffer(0)]],
    constant MaterialUniforms* materials [[buffer(1)]],
    constant int& materialIndex [[buffer(2)]],
    constant ShadowUniforms& shadow [[buffer(3)]],
    depth2d<float> shadowMap [[texture(5)]]
) {
    int idx = min(max(materialIndex, 0), 5);
    MaterialUniforms material = materials[idx];
    float3 N = normalize(in.worldNormal);
    float3 V = normalize(in.viewDirection);
    
    float3 finalColor = float3(0.0);
    
    float3 F0 = mix(float3(0.04), material.albedo, material.metallic);
    
    for (int i = 0; i < lighting.activeLightCount && i < MAX_LIGHTS; i++) {
        Light light = lighting.lights[i];
        
        float3 L;
        float attenuation = 1.0;
        
        if (light.type == 0) {
            L = normalize(light.position);
        } else {
            float3 toLight = light.position - in.worldPosition;
            float dist = length(toLight);
            L = toLight / dist;
            attenuation = saturate(1.0 - dist / light.radius);
            attenuation *= attenuation;
        }

        float shadowFactor = 1.0;
        if (light.type == 0) {
            shadowFactor = computeShadowFactor(in.worldPosition, shadow, shadowMap);
        }
        
        float3 H = normalize(V + L);
        float NdotL = max(dot(N, L), 0.0);
        float NdotV = max(dot(N, V), 0.0);
        float VdotH = max(dot(V, H), 0.0);
        
        float3 F = fresnelSchlick3D(VdotH, F0);
        float D = distributionGGX3D(N, H, material.roughness);
        float G = geometrySmith3D(N, V, L, material.roughness);
        
        float3 numerator = D * G * F;
        float denominator = 4.0 * NdotV * NdotL + 0.0001;
        float3 specular = numerator / denominator;
        
        float3 kD = (1.0 - F) * (1.0 - material.metallic);
        float3 diffuse = kD * material.albedo / PI_3D;
        
        finalColor += (diffuse + specular) * light.color * light.intensity * NdotL * attenuation * shadowFactor;
    }
    
    finalColor += material.albedo * lighting.ambientColor * material.ao * (1.0 - material.metallic * 0.5);
    finalColor += calculateRimLight(N, V, lighting.rimLightDirection, 
                                    lighting.rimLightIntensity * 1.5, float3(1.0, 0.98, 0.95));
    finalColor += material.emissive;
    
    return float4(finalColor, 1.0);
}

// MARK: - Post-Process (Fog/GodRays/Vignette) - Unified (PostProcessVertexOut3D)

struct FogCompositeUniformsPP {
    float densityPermille;        // 0-1000
    float3 fogColor;              // 0-1
    float2 noiseOffset;           // uv offset
    float depthStart;             // 0-1
    float depthEnd;               // 0-1
    float noiseScale;             // uv scale
    float fogMultiplier;          // extra multiplier
};

// MARK: - SSAO (PP) – lightweight, depth-only grounding

struct SsaoUniformsPP {
    float2 invResolution;
    float radiusPx;     // sampling radius in pixels
    float strength;     // 0..2
    float bias;         // depth bias
    uint mistBank;      // the opaque world pass supplies per-pixel transmission
};

// MARK: - TAA-lite (PP) – history accumulation without motion vectors (safe baseline)

struct TaaUniformsPP {
    float2 invResolution;
    float feedback;          // 0..1 (history weight)
    float depthReject;       // reject history if |depth - prevDepth| > threshold (in 0..1 depth)
    float _pad;
};

fragment float4 fogCompositeFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    texture2d<float> noiseTexture [[texture(1)]],
    texture2d<float> depthMaskTexture [[texture(2)]],
    sampler textureSampler [[sampler(0)]],
    constant FogCompositeUniformsPP& uniforms [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, picture), picture));

    // The noise and the depth mask span the picture, whatever part of the target it fills.
    float2 uv = in.texCoord;
    float depth = 1.0 - uv.y;
    float depthMask = depthMaskTexture.sample(textureSampler, uv).r;
    depth *= depthMask;

    float fogFactor = saturate((depth - uniforms.depthStart) / (uniforms.depthEnd - uniforms.depthStart));
    float2 noiseUV = uv * uniforms.noiseScale + uniforms.noiseOffset;
    float noiseValue = noiseTexture.sample(textureSampler, noiseUV).r;
    fogFactor *= (0.75 + noiseValue * 0.6);
    fogFactor *= (uniforms.densityPermille / 1000.0) * uniforms.fogMultiplier;
    fogFactor = saturate(fogFactor);

    float3 finalColor = mix(sceneColor.rgb, uniforms.fogColor, fogFactor);
    return float4(finalColor, sceneColor.a);
}

// Authored 3D scenery has a depth buffer. The legacy parallax depth-mask and
// animated image noise describe a fixed 2D camera and cannot follow this view.
struct WorldDepthFogUniforms {
    float4 colorAndDensity;
    float4 depthRange; // near, far, start distance, maximum opacity
    uint mistBank;
};

fragment float4 worldDepthFogFragmentShader(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> color [[texture(0)]],
    depth2d<float> depth [[texture(1)]],
    sampler imageSampler [[sampler(0)]],
    constant WorldDepthFogUniforms& fog [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    float2 at = inPicture(pictureUV(in.texCoord, picture), picture);
    float4 base = color.sample(imageSampler,at);
    constexpr sampler depthSampler(address::clamp_to_edge,filter::nearest);
    float value = depth.sample(depthSampler,at);
    if (value >= 1.0) return base;
    float near = fog.depthRange.x, far = fog.depthRange.y;
    float distance = near*far/max(far-value*(far-near),.0001);
    float opacity = min(fog.depthRange.w,1-exp(-max(0.0,distance-fog.depthRange.z)*fog.colorAndDensity.w));
    if (fog.mistBank != 0) opacity *= saturate(base.a);
    return float4(mix(base.rgb,fog.colorAndDensity.rgb,opacity),base.a);
}

fragment float4 ssaoCompositeFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> colorTexture [[texture(0)]],
    depth2d<float> depthTexture [[texture(1)]],
    sampler textureSampler [[sampler(0)]],
    constant SsaoUniformsPP& u [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    float2 uv = inPicture(pictureUV(in.texCoord, picture), picture);
    float4 source = colorTexture.sample(textureSampler, uv);
    float3 base = source.rgb;
    float transmission = u.mistBank != 0 ? saturate(source.a) : 1.;

    constexpr sampler ds(address::clamp_to_edge, filter::nearest);
    float d0 = depthTexture.sample(ds, uv);
    // If depth is 1.0 everywhere (no 3D), skip AO.
    if (d0 >= 0.9999 || u.strength <= 0.0001) {
        return float4(base, 1.0);
    }

    // Simple depth-compare AO: count occluding neighbors (closer depth).
    float2 stepUV = u.invResolution * max(1.0, u.radiusPx);
    float ao = 0.0;
    float w = 0.0;

    float2 dirs[8] = {
        float2( 1,  0), float2(-1,  0), float2( 0,  1), float2( 0, -1),
        float2( 1,  1), float2(-1,  1), float2( 1, -1), float2(-1, -1)
    };

    for (int i = 0; i < 8; i++) {
        float2 duv = dirs[i] * stepUV;
        float dn = depthTexture.sample(ds, inPicture(uv + duv, picture));
        // Neighbor closer than center -> occlusion.
        float occ = step(dn + u.bias, d0);
        // Weight reduces diagonal over-darkening.
        float wi = (i < 4) ? 1.0 : 0.707;
        ao += occ * wi;
        w += wi;
    }

    ao = (w > 0.0) ? (ao / w) : 0.0;
    float aoFactor = 1.0 - transmission * saturate(ao * u.strength);

    // Slightly preserve highlights by applying AO in luma space.
    float luma = dot(base, float3(0.2126, 0.7152, 0.0722));
    float preserve = saturate(luma * 1.25);
    float3 shaded = base * mix(aoFactor, 1.0, preserve * 0.35);

    return float4(shaded, 1.0);
}

fragment float4 taaResolveFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> currentColor [[texture(0)]],
    texture2d<float> historyColor [[texture(1)]],
    depth2d<float> depthTexture [[texture(2)]],
    sampler textureSampler [[sampler(0)]],
    constant TaaUniformsPP& u [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    // The history holds the previous frame in the same part of its target.
    float2 uv = inPicture(pictureUV(in.texCoord, picture), picture);

    float3 cur = currentColor.sample(textureSampler, uv).rgb;
    float3 hist = historyColor.sample(textureSampler, uv).rgb;

    constexpr sampler ds(address::clamp_to_edge, filter::nearest);
    float d = depthTexture.sample(ds, uv);

    // If depth is missing (no 3D), just return current.
    if (d >= 0.9999) {
        return float4(cur, 1.0);
    }

    // Neighborhood clamp (reduce ghosting without motion vectors)
    float2 px = u.invResolution;
    float3 n1 = currentColor.sample(textureSampler, inPicture(uv + float2( px.x, 0), picture)).rgb;
    float3 n2 = currentColor.sample(textureSampler, inPicture(uv + float2(-px.x, 0), picture)).rgb;
    float3 n3 = currentColor.sample(textureSampler, inPicture(uv + float2(0,  px.y), picture)).rgb;
    float3 n4 = currentColor.sample(textureSampler, inPicture(uv + float2(0, -px.y), picture)).rgb;
    float3 minC = min(cur, min(min(n1, n2), min(n3, n4)));
    float3 maxC = max(cur, max(max(n1, n2), max(n3, n4)));
    float3 histClamped = clamp(hist, minC, maxC);

    float feedback = saturate(u.feedback);
    float3 outC = mix(cur, histClamped, feedback);
    return float4(outC, 1.0);
}

fragment float4 godRaysSimpleFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant GodRayUniforms& uniforms [[buffer(0)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, in.texCoord);

    float dist = distance(in.texCoord, uniforms.lightPosition);
    float rayStrength = 1.0 - saturate(dist * 1.5);
    rayStrength = pow(rayStrength, 2.0);
    float noiseVal = noise(in.texCoord * 20.0 + uniforms.lightPosition * 10.0);
    rayStrength *= (0.8 + noiseVal * 0.4);
    float intensity = uniforms.intensityPermille / 1000.0;
    rayStrength *= intensity;

    float3 godRayColor = float3(1.0, 0.95, 0.8) * rayStrength * 0.3;
    float3 finalColor = sceneColor.rgb + godRayColor;
    return float4(finalColor, sceneColor.a);
}

fragment float4 vignetteFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    texture3d<float> lutTexture [[texture(1)]],
    sampler textureSampler [[sampler(0)]],
    constant VignetteUniforms& uniforms [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, picture), picture));

    // Tonemap + Color grading (LDR output)
    float3 hdr = max(sceneColor.rgb, 0.0) * max(0.0, uniforms.exposure);
    hdr *= whiteBalanceMul(uniforms.temperature, uniforms.tint);
    float3 graded = applyTonemap(hdr, uniforms.tonemapMode);
    graded = (graded - 0.5) * uniforms.contrast + 0.5;
    float luma = dot(graded, float3(0.2126, 0.7152, 0.0722));
    graded = mix(float3(luma), graded, uniforms.saturation);
    graded = saturate(graded);
    graded = applyLUT3D(graded, lutTexture, textureSampler, uniforms.lutStrength);

    float2 center = float2(0.5, 0.5);
    float dist = distance(in.texCoord, center);

    float vignetteIntensity = uniforms.intensityPermille / 1000.0;
    float vignette = smoothstep(uniforms.radius, uniforms.radius - uniforms.softness, dist);
    vignette = mix(1.0, vignette, vignetteIntensity);

    float glowIntensity = uniforms.glowIntensityPermille / 1000.0;
    float glow = smoothstep(0.5, 0.0, dist) * glowIntensity;

    float3 finalColor = graded * vignette;
    finalColor += uniforms.glowColor.xyz * glow;

    return float4(finalColor, sceneColor.a);
}

// MARK: - FXAA (PP)

struct FxaaUniformsPP {
    float2 invResolution;        // 1/width, 1/height
    float edgeThreshold;         // typical ~0.125
    float edgeThresholdMin;      // typical ~0.0625
    float subpix;                // typical ~0.75
};

inline float edgeLuma(float3 rgb) {
    return dot(rgb, float3(.299, .587, .114));
}

// Follow the boundary in both directions, starting with the two adjacent
// samples already in the 3x3 neighbourhood. Beyond those, read halfway
// across the edge so either side of a straight boundary has the same weight.
inline float edgeCoverage(texture2d<float> image, sampler linearClamp, float2 start, float2 along,
                          float2 neighbours, float midpoint, float jump) {
    float2 difference = neighbours - midpoint;
    float2 distance = 1;
    float threshold = .25 * abs(jump);
    constexpr float3 probes = float3(2, 4, 7);
    for (int i = 0; i < 3; ++i) {
        bool2 seeking = abs(difference) < threshold;
        if (!any(seeking)) break;
        if (seeking.x) {
            difference.x = edgeLuma(image.sample(linearClamp, start - along * probes[i], level(0)).rgb) - midpoint;
            distance.x = probes[i];
        }
        if (seeking.y) {
            difference.y = edgeLuma(image.sample(linearClamp, start + along * probes[i], level(0)).rgb) - midpoint;
            distance.y = probes[i];
        }
    }
    // A run without a turn continues at least one more probe interval.
    distance = select(distance, float2(10), abs(difference) < threshold);
    float turn = distance.x < distance.y ? difference.x : difference.y;
    if (turn * jump <= 0) return 0;
    return .5 - min(distance.x, distance.y) / (distance.x + distance.y);
}

fragment float4 fxaaFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> inputTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant FxaaUniformsPP& u [[buffer(0)]]
) {
    float2 uv = in.texCoord;
    float2 x = float2(u.invResolution.x, 0), y = float2(0, u.invResolution.y);
    float3 center = inputTexture.sample(textureSampler, uv, level(0)).rgb;
    float3 west = inputTexture.sample(textureSampler, uv - x, level(0)).rgb;
    float3 east = inputTexture.sample(textureSampler, uv + x, level(0)).rgb;
    float3 north = inputTexture.sample(textureSampler, uv - y, level(0)).rgb;
    float3 south = inputTexture.sample(textureSampler, uv + y, level(0)).rgb;
    float m = edgeLuma(center), w = edgeLuma(west), e = edgeLuma(east), n = edgeLuma(north), s = edgeLuma(south);
    float low = min(m, min(min(n, s), min(w, e)));
    float high = max(m, max(max(n, s), max(w, e)));
    float contrast = high - low;
    if (contrast <= max(u.edgeThresholdMin, high * u.edgeThreshold)) return float4(center, 1);

    float nw = edgeLuma(inputTexture.sample(textureSampler, uv - x - y, level(0)).rgb);
    float ne = edgeLuma(inputTexture.sample(textureSampler, uv + x - y, level(0)).rgb);
    float sw = edgeLuma(inputTexture.sample(textureSampler, uv - x + y, level(0)).rgb);
    float se = edgeLuma(inputTexture.sample(textureSampler, uv + x + y, level(0)).rgb);

    // Weight the central row/column twice. The larger second difference
    // locates the edge normal, including on narrow lines with no net slope.
    float acrossX = 2 * abs(w + e - 2*m) + abs(nw + ne - 2*n) + abs(sw + se - 2*s);
    float acrossY = 2 * abs(n + s - 2*m) + abs(nw + sw - 2*w) + abs(ne + se - 2*e);
    bool vertical = acrossX >= acrossY;
    float negative = vertical ? w : n;
    float positive = vertical ? e : s;
    bool forward = abs(positive - m) > abs(negative - m);
    float jump = (forward ? positive : negative) - m;
    float2 normal = (vertical ? x : y) * (forward ? 1 : -1);
    float2 adjacent = vertical ? float2(n, s) + (forward ? float2(ne, se) : float2(nw, sw))
                               : float2(w, e) + (forward ? float2(sw, se) : float2(nw, ne));
    float area = edgeCoverage(inputTexture, textureSampler, uv + .5 * normal, vertical ? y : x,
                              .5 * adjacent, m + .5 * jump, jump);

    // A straight, aligned line has zero variation along it. Leave it sharp.
    // For bent subpixel features, limit the blend to a fraction of one texel.
    float mean = (2 * (n + s + e + w) + nw + ne + sw + se) / 12;
    float local = smoothstep(.2, .83, abs(mean - m) / contrast);
    float variation = smoothstep(.03, 1., min(acrossX, acrossY) / contrast);
    float weight = max(.7 * area, .5 * u.subpix * local * variation);
    weight *= smoothstep(.1, .55, abs(jump) / contrast);
    float3 neighbour = vertical ? (forward ? east : west) : (forward ? south : north);
    return float4(mix(center, neighbour, weight), 1);
}

// MARK: - 3D Character Grounding Shadow (simple radial)

struct ShadowUniformsPP {
    float intensity;   // 0..1
    float softness;    // 0..1
    float _pad0;
    float _pad1;
};

fragment float4 characterGroundShadowFragmentShader(
    VertexOut in [[stage_in]],
    constant ShadowUniformsPP& u [[buffer(0)]]
) {
    // texCoord assumed 0..1 over quad
    float2 p = in.texCoord * 2.0 - 1.0; // -1..1
    // Elliptical falloff
    float r = length(float2(p.x * 1.0, p.y * 1.35));
    float a = 1.0 - smoothstep(0.2, max(0.2001, u.softness), r);
    a *= u.intensity * in.color.a;
    return float4(0.0, 0.0, 0.0, saturate(a));
}

/// Bloom 提取高亮片段着色器
fragment float4 bloomExtractFragmentShader(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]]
) {
    float4 color = sceneTexture.sample(textureSampler, in.texCoord);
    
    float brightness = dot(color.rgb, float3(0.2126, 0.7152, 0.0722));
    
    if (brightness > 0.8) {
        return float4(color.rgb * (brightness - 0.8) / 0.2, 1.0);
    }
    return float4(0.0, 0.0, 0.0, 1.0);
}

// MARK: - Bloom Extract (PP Variant, tunable)

struct BloomExtractUniformsPP {
    float threshold;   // 0-1
    float knee;        // 0-1
    float intensity;   // multiplier
    float _pad;
};

fragment float4 bloomExtractFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant BloomExtractUniformsPP& u [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    float3 c = sceneTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, picture), picture)).rgb;
    float luma = dot(c, float3(0.2126, 0.7152, 0.0722));

    float x = luma - u.threshold;
    float soft = saturate(x / max(0.0001, u.knee));
    float m = soft * soft;
    float gain = saturate(m * u.intensity);

    return float4(c * gain, 1.0);
}

/// Bloom 模糊片段着色器 (高斯模糊)
fragment float4 bloomBlurFragmentShader(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> inputTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant float2& direction [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    float2 texelSize = 1.0 / float2(inputTexture.get_width(), inputTexture.get_height());

    float weights[5] = { 0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216 };

    float2 uv = pictureUV(in.texCoord, picture);
    float3 result = inputTexture.sample(textureSampler, inPicture(uv, picture)).rgb * weights[0];

    for (int i = 1; i < 5; i++) {
        float2 offset = direction * texelSize * float(i);
        result += inputTexture.sample(textureSampler, inPicture(uv + offset, picture)).rgb * weights[i];
        result += inputTexture.sample(textureSampler, inPicture(uv - offset, picture)).rgb * weights[i];
    }
    
    return float4(result, 1.0);
}

/// Bloom 合成片段着色器
fragment float4 bloomCompositeFragmentShader(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    texture2d<float> bloomTexture [[texture(1)]],
    sampler textureSampler [[sampler(0)]],
    constant float& bloomIntensity [[buffer(0)]],
    constant ContentRect& picture [[buffer(1)]],
    constant ContentRect& bloom [[buffer(2)]]
) {
    float4 sceneColor = sceneTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, picture), picture));
    float4 bloomColor = bloomTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, bloom), bloom));
    
    float3 finalColor = sceneColor.rgb + bloomColor.rgb * bloomIntensity;
    
    return float4(finalColor, sceneColor.a);
}

// MARK: - Copy / Blit (PP)

fragment float4 copyFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> srcTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant ContentRect& picture [[buffer(1)]]
) {
    return srcTexture.sample(textureSampler, inPicture(pictureUV(in.texCoord, picture), picture));
}

// MARK: - Pack 2D Particle Point-Sprite (High Performance)

struct PackParticle {
    float2 position01;    // 0..1
    float2 velocity;      // 0..1 space per second
    float4 color;         // rgba
    float size;           // pixels
    float life;           // 0..1 (1=born)
    float maxLife;        // seconds
    uint seed;            // per-particle seed
    uint _pad;
};

struct PackParticleUniforms {
    float2 viewportSize;
};

struct PackParticleVertexOut {
    float4 position [[position]];
    float4 color;
    float life;
    float pointSize [[point_size]];
};

vertex PackParticleVertexOut packParticleVertexShader(
    uint vid [[vertex_id]],
    const device PackParticle* particles [[buffer(0)]],
    constant PackParticleUniforms& u [[buffer(1)]]
) {
    PackParticleVertexOut out;
    PackParticle p = particles[vid];

    float2 ndc = p.position01 * 2.0 - 1.0;
    ndc.y = -ndc.y;
    out.position = float4(ndc, 0.0, 1.0);

    out.color = p.color;
    out.life = p.life;
    out.pointSize = max(1.0, p.size) * (1.0 - p.life * 0.35);
    return out;
}

fragment float4 packParticleFragmentShader(
    PackParticleVertexOut in [[stage_in]],
    float2 pointCoord [[point_coord]],
    texture2d<float> spriteTexture [[texture(0)]]
) {
    constexpr sampler s(address::clamp_to_edge, filter::linear);
    float4 sprite = spriteTexture.sample(s, pointCoord);

    // soft edge
    float dist = length(pointCoord - 0.5) * 2.0;
    float radial = 1.0 - smoothstep(0.8, 1.0, dist);

    float3 color = in.color.rgb * sprite.rgb;
    float alpha = sprite.a * radial;

    // slight glow
    float glow = exp(-dist * 2.0);
    color += in.color.rgb * glow * 0.25;

    alpha *= in.color.a * (1.0 - in.life);
    return float4(color, alpha);
}

// MARK: - Pack 2D Particle Compute Update (GPU sim)

struct PackParticleUpdateUniforms {
    float dt;
    float windPhase;
    float windStrength;
    float2 windDirection;   // normalized
    uint frameIndex;
    float minLife;
    float maxLife;
};

inline uint lcg(uint x) {
    return x * 1664525u + 1013904223u;
}

inline float rand01(uint x) {
    return float(x & 0x00FFFFFFu) / float(0x01000000u);
}

kernel void packParticleUpdateKernel(
    device PackParticle* particles [[buffer(0)]],
    constant PackParticleUpdateUniforms& u [[buffer(1)]],
    uint id [[thread_position_in_grid]]
) {
    // NOTE: caller must dispatch exactly particleCount threads (or guard externally)
    PackParticle p = particles[id];

    // life: 1..0
    float lifeNorm = p.life;
    float lifeSeconds = lifeNorm * max(0.001, p.maxLife);
    lifeSeconds -= u.dt;
    lifeNorm = saturate(lifeSeconds / max(0.001, p.maxLife));

    // respawn
    if (lifeNorm <= 0.001) {
        uint s = lcg(p.seed ^ u.frameIndex ^ (id * 747796405u));
        float rx = rand01(s); s = lcg(s);
        float ry = rand01(s); s = lcg(s);
        float rvx = rand01(s) * 2.0 - 1.0; s = lcg(s);
        float rvy = rand01(s) * 2.0 - 1.0; s = lcg(s);
        float rl = rand01(s);

        p.position01 = float2(rx, ry);
        p.velocity = float2(rvx, rvy) * 0.02;
        p.maxLife = mix(u.minLife, u.maxLife, rl);
        lifeNorm = 1.0;
        p.seed = s;
    }

    // wind influence (subtle, coupled to phase)
    float phase = u.windPhase + float(id) * 0.01;
    float w = sin(phase) * u.windStrength * 0.015;
    float2 wind = u.windDirection * w;

    // integrate
    p.position01 += (p.velocity + wind) * u.dt;
    // wrap
    p.position01 = fract(p.position01 + 1.0);

    // fade alpha in color
    p.life = lifeNorm;
    p.color.w = p.color.w; // keep base alpha; fragment already modulates by (1-life)

    particles[id] = p;
}

// MARK: - Shadow Shader

/// 阴影顶点着色器
vertex float4 shadowVertexShader(
    CharacterVertexIn in [[stage_in]],
    constant float4x4& lightViewProjection [[buffer(1)]],
    constant BoneMatrices& bones [[buffer(2)]]
) {
    float4x4 skinMatrix = bones.bones[in.boneIndices.x] * in.boneWeights.x
                        + bones.bones[in.boneIndices.y] * in.boneWeights.y
                        + bones.bones[in.boneIndices.z] * in.boneWeights.z
                        + bones.bones[in.boneIndices.w] * in.boneWeights.w;
    
    float4 skinnedPosition = skinMatrix * float4(in.position, 1.0);
    return lightViewProjection * skinnedPosition;
}

/// 阴影片段着色器 (深度输出)
fragment float shadowFragmentShader(float4 position [[position]]) {
    return position.z;
}

// MARK: - Spiritual Particle Shader (灵气粒子)

/// 粒子顶点输入
struct ParticleVertexIn3D {
    float3 position [[attribute(0)]];
    float2 uv [[attribute(1)]];
    float4 color [[attribute(2)]];
    float size [[attribute(3)]];
    float life [[attribute(4)]];
};

/// 粒子顶点输出
struct ParticleVertexOut3D {
    float4 position [[position]];
    float2 uv;
    float4 color;
    float life;
    float pointSize [[point_size]];
};

/// 灵气粒子顶点着色器
vertex ParticleVertexOut3D spiritualParticleVertexShader(
    ParticleVertexIn3D in [[stage_in]],
    constant CharacterUniforms& uniforms [[buffer(1)]]
) {
    ParticleVertexOut3D out;
    
    float4 worldPosition = uniforms.modelMatrix * float4(in.position, 1.0);
    out.position = uniforms.viewProjectionMatrix * worldPosition;
    out.uv = in.uv;
    out.color = in.color;
    out.life = in.life;
    out.pointSize = in.size * (1.0 - in.life * 0.5);
    
    return out;
}

/// 灵气粒子片段着色器
fragment float4 spiritualParticleFragmentShader(
    ParticleVertexOut3D in [[stage_in]],
    texture2d<float> particleTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]]
) {
    float4 texColor = particleTexture.sample(textureSampler, in.uv);
    
    float alpha = texColor.a * in.color.a * (1.0 - in.life);
    float3 glowColor = in.color.rgb * (1.0 + (1.0 - in.life) * 0.5);
    
    return float4(glowColor * texColor.rgb, alpha);
}

// ============================================================================
// MARK: - 苍云界程序化场景渲染 (Cangyun Procedural Scene)
// ============================================================================

// MARK: - 噪声函数库

inline float hash3D(float3 p) {
    return fract(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453);
}

/// 2D 值噪声
inline float valueNoise(float2 p) {
    float2 i = floor(p);
    float2 f = fract(p);
    
    // 四角采样
    float a = hash(i);
    float b = hash(i + float2(1.0, 0.0));
    float c = hash(i + float2(0.0, 1.0));
    float d = hash(i + float2(1.0, 1.0));
    
    // 平滑插值
    float2 u = f * f * (3.0 - 2.0 * f);
    
    return mix(mix(a, b, u.x), mix(c, d, u.x), u.y);
}

/// 3D 值噪声
inline float valueNoise3D(float3 p) {
    float3 i = floor(p);
    float3 f = fract(p);
    
    float3 u = f * f * (3.0 - 2.0 * f);
    
    float n000 = hash3D(i);
    float n100 = hash3D(i + float3(1, 0, 0));
    float n010 = hash3D(i + float3(0, 1, 0));
    float n110 = hash3D(i + float3(1, 1, 0));
    float n001 = hash3D(i + float3(0, 0, 1));
    float n101 = hash3D(i + float3(1, 0, 1));
    float n011 = hash3D(i + float3(0, 1, 1));
    float n111 = hash3D(i + float3(1, 1, 1));
    
    float nx00 = mix(n000, n100, u.x);
    float nx10 = mix(n010, n110, u.x);
    float nx01 = mix(n001, n101, u.x);
    float nx11 = mix(n011, n111, u.x);
    
    float nxy0 = mix(nx00, nx10, u.y);
    float nxy1 = mix(nx01, nx11, u.y);
    
    return mix(nxy0, nxy1, u.z);
}

/// 2D 分形布朗运动 (FBM)
inline float fbm2D(float2 p, int octaves, float lacunarity, float persistence) {
    float value = 0.0;
    float amplitude = 1.0;
    float frequency = 1.0;
    float maxValue = 0.0;
    
    for (int i = 0; i < octaves; i++) {
        value += amplitude * valueNoise(p * frequency);
        maxValue += amplitude;
        amplitude *= persistence;
        frequency *= lacunarity;
    }
    
    return value / maxValue;
}

/// 3D 分形布朗运动 (FBM)
inline float fbm3D(float3 p, int octaves, float lacunarity, float persistence) {
    float value = 0.0;
    float amplitude = 1.0;
    float frequency = 1.0;
    float maxValue = 0.0;
    
    for (int i = 0; i < octaves; i++) {
        value += amplitude * valueNoise3D(p * frequency);
        maxValue += amplitude;
        amplitude *= persistence;
        frequency *= lacunarity;
    }
    
    return value / maxValue;
}

/// 山脊噪声 (用于山脉)
inline float ridgeNoise(float2 p, int octaves) {
    float value = 0.0;
    float amplitude = 1.0;
    float frequency = 1.0;
    float maxValue = 0.0;
    
    for (int i = 0; i < octaves; i++) {
        float n = valueNoise(p * frequency);
        n = 1.0 - abs(n * 2.0 - 1.0);  // 山脊变换
        n = n * n;  // 锐化
        value += amplitude * n;
        maxValue += amplitude;
        amplitude *= 0.5;
        frequency *= 2.0;
    }
    
    return value / maxValue;
}

// MARK: - 场景统一变量

/// 苍云界场景统一变量
/// 注意: 与 Swift CangyunSceneUniforms 结构体对齐匹配
struct CangyunSceneUniforms {
    float time;
    float timeOfDay;          // 0=午夜, 0.5=正午, 1=午夜
    float2 windDirection;
    float windStrength;
    float _pad0;              // 对齐填充
    float2 viewportSize;
    float2 _pad1;             // 对齐到 16 字节边界
    float4 sunDirection;      // xyz = 方向, w = 忽略
    float4 sunColor;          // xyz = 颜色, w = 忽略
    float4 ambientColor;      // xyz = 颜色, w = 忽略
    float fogDensity;
    float3 _pad2;             // 对齐填充
    float4 fogColor;          // xyz = 颜色, w = 忽略
    float cloudDensity;
    float cloudHeight;
    float2 _pad3;             // 对齐填充
};

/// 山脉层数据
/// 注意: 与 Swift MountainLayerData 结构体对齐匹配
struct MountainLayerData {
    float depth;              // 0=最远, 1=最近
    float heightScale;        // 山峰高度
    float noiseFrequency;     // 噪声频率
    float noiseLacunarity;    // 噪声倍频
    float noisePersistence;   // 噪声持续度
    int noiseOctaves;         // 噪声八度
    float2 _pad0;             // 对齐到 16 字节边界
    float4 baseColor;         // xyz = 颜色, w = 忽略
    float4 atmosphericTint;   // xyz = 颜色, w = 忽略
    float swayAmount;         // 风动幅度
    float _pad1;              // 对齐填充
    float2 _pad2;             // 对齐填充
};

/// 建筑数据
/// 注意: 与 Swift BuildingData 结构体对齐匹配
struct BuildingData {
    int type;                 // 建筑类型
    float _pad0;              // 对齐填充
    float2 position;          // 位置 (归一化)
    float scale;              // 缩放
    float depth;              // 深度
    float rotation;           // 旋转
    float _pad1;              // 对齐填充
    float4 _pad2;             // 对齐到 32 字节
};

// MARK: - 全屏四边形顶点

/// 场景顶点输入
struct SceneVertexIn {
    float2 position [[attribute(0)]];
    float2 uv [[attribute(1)]];
};

/// 场景顶点输出
struct SceneVertexOut {
    float4 position [[position]];
    float2 uv;
};

/// 全屏四边形顶点着色器 (用于场景渲染)
vertex SceneVertexOut cangyunFullscreenVertex(SceneVertexIn in [[stage_in]]) {
    SceneVertexOut out;
    out.position = float4(in.position, 0.0, 1.0);
    out.uv = in.uv;
    
    return out;
}

// MARK: - 天空着色器

/// 天空片段着色器
fragment float4 cangyunSkyFragmentShader(
    SceneVertexOut in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]]
) {
    float2 uv = in.uv;
    float timeOfDay = uniforms.timeOfDay;

    float dayFactor = smoothstep(0.2, 0.35, timeOfDay) - smoothstep(0.65, 0.8, timeOfDay);
    float3 dayTop = float3(0.38, 0.58, 0.9);
    float3 dayBottom = float3(0.7, 0.8, 0.95);
    float3 nightTop = float3(0.02, 0.03, 0.07);
    float3 nightBottom = float3(0.08, 0.09, 0.16);

    float3 topColor = mix(nightTop, dayTop, dayFactor);
    float3 bottomColor = mix(nightBottom, dayBottom, dayFactor);
    float3 skyColor = mix(bottomColor, topColor, pow(uv.y, 0.8));

    return float4(skyColor, 1.0);
}

// MARK: - 山脉着色器

/// 云影计算前向声明 (Task 5.5)
inline float calculateCloudShadow(float2 uv, float time, float2 windDirection, float cloudDensity);

/// 山脉高度计算
inline float calculateMountainHeight(float x, float time, constant MountainLayerData& layer) {
    float2 noiseCoord = float2(x * layer.noiseFrequency + time * layer.swayAmount * 0.1, 0.0);
    
    float height = 0.0;
    float amplitude = 1.0;
    float frequency = 1.0;
    
    for (int i = 0; i < layer.noiseOctaves; i++) {
        float n = valueNoise(noiseCoord * frequency);
        // 山脊变换使山峰更尖锐
        n = 1.0 - abs(n * 2.0 - 1.0);
        n = pow(n, 1.5);
        height += amplitude * n;
        amplitude *= layer.noisePersistence;
        frequency *= layer.noiseLacunarity;
    }
    
    return height * layer.heightScale;
}

/// 山脉片段着色器 (带云影 Task 5.5)
fragment float4 cangyunMountainFragmentShader(
    SceneVertexOut in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]],
    constant MountainLayerData& layer [[buffer(1)]]
) {
    float2 uv = in.uv;
    
    // 计算山脉高度
    float height = calculateMountainHeight(uv.x, uniforms.time, layer);
    
    // 山脉基线位置 (根据深度调整)
    float baseline = 0.1 + layer.depth * 0.3;
    
    // 山脉轮廓
    float mountain = step(uv.y, baseline + height);
    
    if (mountain < 0.5) {
        discard_fragment();
    }
    
    // 大气透视 - 远山更蓝更淡
    float atmosphericFactor = 1.0 - layer.depth;
    float3 color = mix(layer.baseColor.xyz, layer.atmosphericTint.xyz, atmosphericFactor * 0.7);
    
    // 光照
    float dayFactor = smoothstep(0.2, 0.35, uniforms.timeOfDay) - smoothstep(0.65, 0.8, uniforms.timeOfDay);
    float3 lightColor = mix(float3(0.3, 0.35, 0.5), uniforms.sunColor.xyz, dayFactor);
    
    // 简单的坡度光照
    float slopeLight = 0.6 + 0.4 * (1.0 - (uv.y - baseline) / height);
    color *= lightColor * slopeLight;
    
    // Task 5.5: 云影效果 - 云层投射阴影到地形
    // 只对中近景山脉应用云影 (深度 > 0.3)
    if (layer.depth > 0.3) {
        float cloudShadow = calculateCloudShadow(uv, uniforms.time, uniforms.windDirection, uniforms.cloudDensity);
        // 云影使地形变暗
        color *= (1.0 - cloudShadow * dayFactor);  // 夜间云影不明显
    }
    
    // 雾效
    float fogAmount = (1.0 - layer.depth) * uniforms.fogDensity * 0.5;
    color = mix(color, uniforms.fogColor.xyz, fogAmount);
    
    return float4(color, 1.0);
}

// MARK: - 云海着色器

/// 计算山脉遮挡深度 (Task 5.4)
inline float getMountainOcclusionDepth(float2 uv, float time) {
    // 采样多层山脉高度，返回最近遮挡层的深度
    float occlusionDepth = 0.0;
    
    // 简化的山脉高度采样 (8层)
    float depths[8] = {0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0};
    float heightScales[8] = {0.15, 0.22, 0.28, 0.35, 0.3, 0.2, 0.12, 0.08};
    float frequencies[8] = {0.8, 1.0, 1.2, 1.5, 1.8, 2.0, 2.5, 4.0};
    
    for (int i = 0; i < 8; i++) {
        float freq = frequencies[i];
        float2 noiseCoord = float2(uv.x * freq, 0.0);
        float n = valueNoise(noiseCoord);
        n = 1.0 - abs(n * 2.0 - 1.0);
        n = pow(n, 1.5);
        float height = n * heightScales[i];
        float baseline = 0.1 + depths[i] * 0.3;
        
        // 如果当前像素在山脉轮廓内，记录深度
        if (uv.y < baseline + height) {
            occlusionDepth = max(occlusionDepth, depths[i]);
        }
    }
    
    return occlusionDepth;
}

/// 云海片段着色器 (带山脉遮挡 Task 5.4)
fragment float4 cangyunCloudFragmentShader(
    SceneVertexOut in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]]
) {
    float2 uv = in.uv;
    float time = uniforms.time;
    
    // 云层高度范围
    float cloudBottom = uniforms.cloudHeight - 0.1;
    float cloudTop = uniforms.cloudHeight + 0.15;
    
    // 只在云层高度范围内渲染
    if (uv.y < cloudBottom || uv.y > cloudTop) {
        discard_fragment();
    }
    
    // Task 5.4: 山脉遮挡云层
    // 云层深度 (云在中远景，约 0.3-0.5 深度)
    float cloudDepth = 0.4;
    float mountainOcclusion = getMountainOcclusionDepth(uv, time);
    
    // 如果山脉比云层更近（深度更大），则遮挡云层
    if (mountainOcclusion > cloudDepth + 0.1) {
        discard_fragment();
    }
    
    // 云层 UV (随风移动)
    float2 cloudUV = uv + uniforms.windDirection * time * 0.02;
    
    // 多层噪声叠加
    float density = 0.0;
    density += fbm2D(cloudUV * 3.0, 4, 2.0, 0.5) * 0.6;
    density += fbm2D(cloudUV * 6.0 + float2(time * 0.01, 0), 3, 2.0, 0.5) * 0.3;
    density += fbm2D(cloudUV * 12.0 - float2(0, time * 0.005), 2, 2.0, 0.5) * 0.1;
    
    // 云层边缘淡出
    float edgeFade = smoothstep(cloudBottom, cloudBottom + 0.05, uv.y) 
                   * smoothstep(cloudTop, cloudTop - 0.05, uv.y);
    density *= edgeFade;
    
    // 山脉边缘的云层淡出 (软遮挡)
    float occlusionFade = smoothstep(cloudDepth, cloudDepth + 0.15, mountainOcclusion);
    density *= (1.0 - occlusionFade * 0.7);
    
    // 密度阈值
    density = smoothstep(0.25, 0.7, density) * uniforms.cloudDensity;
    
    if (density < 0.01) {
        discard_fragment();
    }
    
    // 云颜色
    float dayFactor = smoothstep(0.2, 0.35, uniforms.timeOfDay) - smoothstep(0.65, 0.8, uniforms.timeOfDay);
    float3 cloudBright = mix(float3(0.6, 0.65, 0.75), float3(0.95, 0.95, 1.0), dayFactor);
    float3 cloudShadow = mix(float3(0.3, 0.35, 0.45), float3(0.7, 0.72, 0.8), dayFactor);
    
    // 简单的光照
    float lightAmount = fbm2D(cloudUV * 4.0 + float2(0.5, 0.5), 2, 2.0, 0.5);
    float3 cloudColor = mix(cloudShadow, cloudBright, lightAmount);
    
    // 高度亮度渐变与银边
    float heightGlow = smoothstep(cloudBottom, cloudTop, uv.y);
    cloudColor += uniforms.sunColor.xyz * heightGlow * 0.12;
    float rim = smoothstep(0.2, 0.45, density) - smoothstep(0.55, 0.85, density);
    cloudColor += uniforms.sunColor.xyz * rim * 0.25;
    
    // 日出/日落染色
    float dawnDuskFactor = smoothstep(0.15, 0.25, uniforms.timeOfDay) - smoothstep(0.25, 0.35, uniforms.timeOfDay)
                         + smoothstep(0.65, 0.75, uniforms.timeOfDay) - smoothstep(0.75, 0.85, uniforms.timeOfDay);
    cloudColor = mix(cloudColor, float3(1.0, 0.7, 0.5), dawnDuskFactor * 0.4);
    
    return float4(cloudColor, density * 0.95);
}

// MARK: - 云影计算 (Task 5.5)

/// 计算云层投射到地形的阴影
inline float calculateCloudShadow(float2 uv, float time, float2 windDirection, float cloudDensity) {
    // 云影 UV (根据太阳方向偏移)
    float2 shadowOffset = float2(0.05, -0.1);  // 太阳在右上方时的阴影偏移
    float2 shadowUV = uv + shadowOffset + windDirection * time * 0.02;
    
    // 采样云密度
    float shadow = 0.0;
    shadow += fbm2D(shadowUV * 3.0, 3, 2.0, 0.5) * 0.6;
    shadow += fbm2D(shadowUV * 6.0, 2, 2.0, 0.5) * 0.3;
    
    // 阴影强度
    shadow = smoothstep(0.35, 0.55, shadow) * cloudDensity * 0.4;
    
    return shadow;
}


// MARK: - 建筑着色器

/// 矩形 SDF
inline float rectSDF(float2 p, float2 center, float2 size) {
    float2 d = abs(p - center) - size;
    return length(max(d, 0.0)) + min(max(d.x, d.y), 0.0);
}

/// 三角形 SDF
inline float triangleSDF(float2 p, float2 a, float2 b, float2 c) {
    float2 e0 = b - a, e1 = c - b, e2 = a - c;
    float2 v0 = p - a, v1 = p - b, v2 = p - c;
    
    float2 pq0 = v0 - e0 * clamp(dot(v0, e0) / dot(e0, e0), 0.0, 1.0);
    float2 pq1 = v1 - e1 * clamp(dot(v1, e1) / dot(e1, e1), 0.0, 1.0);
    float2 pq2 = v2 - e2 * clamp(dot(v2, e2) / dot(e2, e2), 0.0, 1.0);
    
    float s = sign(e0.x * e2.y - e0.y * e2.x);
    float2 d = min(min(float2(dot(pq0, pq0), s * (v0.x * e0.y - v0.y * e0.x)),
                       float2(dot(pq1, pq1), s * (v1.x * e1.y - v1.y * e1.x))),
                   float2(dot(pq2, pq2), s * (v2.x * e2.y - v2.y * e2.x)));
    
    return -sqrt(d.x) * sign(d.y);
}

/// 中式屋顶曲线
inline float chineseRoofCurve(float x, float width, float height, float curvature) {
    float nx = (x - 0.5) * 2.0 / width;
    float curve = 1.0 - pow(abs(nx), curvature);
    // 飞檐上翘
    float eaveUp = pow(abs(nx), 4.0) * 0.3;
    return height * (curve + eaveUp);
}

/// 生成建筑轮廓
inline float buildingShape(float2 uv, int buildingType, float time) {
    float shape = 1000.0;  // SDF 初始值
    
    if (buildingType == 0) {
        // 宗门大殿 - 大型殿堂
        // 主体
        shape = min(shape, rectSDF(uv, float2(0.5, 0.25), float2(0.35, 0.2)));
        // 屋顶
        float roofY = 0.45 + chineseRoofCurve(uv.x, 0.8, 0.15, 2.5);
        if (uv.y < roofY && uv.y > 0.4 && uv.x > 0.1 && uv.x < 0.9) {
            shape = min(shape, -0.01);
        }
        // 台阶
        shape = min(shape, rectSDF(uv, float2(0.5, 0.08), float2(0.4, 0.05)));
        // 柱子
        for (int i = 0; i < 5; i++) {
            float px = 0.2 + float(i) * 0.15;
            shape = min(shape, rectSDF(uv, float2(px, 0.25), float2(0.015, 0.15)));
        }
    }
    else if (buildingType == 1) {
        // 宗主峰 - 山顶宫殿
        // 主殿
        shape = min(shape, rectSDF(uv, float2(0.5, 0.35), float2(0.25, 0.25)));
        // 多层屋顶
        for (int i = 0; i < 3; i++) {
            float y = 0.55 + float(i) * 0.12;
            float w = 0.35 - float(i) * 0.08;
            float roofY = y + chineseRoofCurve(uv.x, w * 2.0, 0.08, 2.0);
            if (uv.y < roofY && uv.y > y - 0.02 && abs(uv.x - 0.5) < w) {
                shape = min(shape, -0.01);
            }
        }
        // 尖顶
        shape = min(shape, triangleSDF(uv, float2(0.5, 0.9), float2(0.45, 0.75), float2(0.55, 0.75)));
    }
    else if (buildingType == 2) {
        // 炼丹房 - 带烟囱
        // 主体
        shape = min(shape, rectSDF(uv, float2(0.5, 0.2), float2(0.2, 0.15)));
        // 屋顶
        float roofY = 0.35 + chineseRoofCurve(uv.x, 0.5, 0.1, 2.0);
        if (uv.y < roofY && uv.y > 0.32 && uv.x > 0.25 && uv.x < 0.75) {
            shape = min(shape, -0.01);
        }
        // 烟囱
        shape = min(shape, rectSDF(uv, float2(0.65, 0.45), float2(0.03, 0.08)));
    }
    else if (buildingType == 3) {
        // 演武场 - 开放平台
        // 平台
        shape = min(shape, rectSDF(uv, float2(0.5, 0.1), float2(0.4, 0.05)));
        // 围栏柱子
        for (int i = 0; i < 7; i++) {
            float px = 0.15 + float(i) * 0.12;
            shape = min(shape, rectSDF(uv, float2(px, 0.18), float2(0.01, 0.06)));
        }
        // 旗帜
        shape = min(shape, rectSDF(uv, float2(0.2, 0.35), float2(0.005, 0.15)));
        shape = min(shape, rectSDF(uv, float2(0.8, 0.35), float2(0.005, 0.15)));
        // 旗面 (飘动)
        float flagWave = sin(time * 3.0 + uv.y * 10.0) * 0.02;
        shape = min(shape, rectSDF(uv, float2(0.23 + flagWave, 0.42), float2(0.04, 0.06)));
        shape = min(shape, rectSDF(uv, float2(0.77 - flagWave, 0.42), float2(0.04, 0.06)));
    }
    else if (buildingType == 4) {
        // 藏经阁 - 多层塔楼
        float baseWidth = 0.2;
        for (int i = 0; i < 5; i++) {
            float y = 0.1 + float(i) * 0.15;
            float w = baseWidth - float(i) * 0.025;
            // 楼层
            shape = min(shape, rectSDF(uv, float2(0.5, y + 0.05), float2(w, 0.05)));
            // 屋檐
            float roofY = y + 0.12 + chineseRoofCurve(uv.x, w * 2.5, 0.04, 2.0);
            if (uv.y < roofY && uv.y > y + 0.1 && abs(uv.x - 0.5) < w * 1.2) {
                shape = min(shape, -0.01);
            }
        }
        // 塔尖
        shape = min(shape, triangleSDF(uv, float2(0.5, 0.9), float2(0.47, 0.8), float2(0.53, 0.8)));
    }
    else if (buildingType == 5) {
        // 小破屋 - 简陋小屋
        // 主体
        shape = min(shape, rectSDF(uv, float2(0.5, 0.15), float2(0.12, 0.1)));
        // 茅草屋顶
        shape = min(shape, triangleSDF(uv, float2(0.5, 0.35), float2(0.32, 0.22), float2(0.68, 0.22)));
        // 门
        shape = min(shape, rectSDF(uv, float2(0.5, 0.1), float2(0.03, 0.06)));
    }
    
    return shape;
}

/// 窗户图案
inline float windowPattern(float2 uv, int buildingType, float time) {
    float windows = 0.0;
    
    if (buildingType == 0) {
        // 宗门大殿窗户
        for (int i = 0; i < 4; i++) {
            float wx = 0.25 + float(i) * 0.15;
            float wy = 0.25;
            float d = rectSDF(uv, float2(wx, wy), float2(0.02, 0.04));
            windows = max(windows, smoothstep(0.01, 0.0, d));
        }
    }
    else if (buildingType == 1) {
        // 宗主峰窗户
        for (int j = 0; j < 3; j++) {
            for (int i = 0; i < 3; i++) {
                float wx = 0.4 + float(i) * 0.1;
                float wy = 0.4 + float(j) * 0.12;
                float d = rectSDF(uv, float2(wx, wy), float2(0.015, 0.025));
                windows = max(windows, smoothstep(0.01, 0.0, d));
            }
        }
    }
    else if (buildingType == 4) {
        // 藏经阁窗户
        for (int j = 0; j < 5; j++) {
            float wy = 0.15 + float(j) * 0.15;
            for (int i = 0; i < 2; i++) {
                float wx = 0.45 + float(i) * 0.1;
                float d = rectSDF(uv, float2(wx, wy), float2(0.012, 0.02));
                windows = max(windows, smoothstep(0.01, 0.0, d));
            }
        }
    }
    else if (buildingType == 5) {
        // 小破屋窗户
        float d = rectSDF(uv, float2(0.55, 0.18), float2(0.02, 0.025));
        windows = smoothstep(0.01, 0.0, d);
    }
    
    // 灯光闪烁
    float flicker = 0.8 + 0.2 * sin(time * 2.0 + hash(uv) * 10.0);
    return windows * flicker;
}

// MARK: - 连接结构 (Task 6.5)

/// 石桥 SDF
inline float bridgeShape(float2 uv, float2 start, float2 end, float width, float archHeight) {
    // 桥面方向
    float2 dir = normalize(end - start);
    float len = length(end - start);
    
    // 局部坐标
    float2 local = uv - start;
    float along = dot(local, dir);
    float across = dot(local, float2(-dir.y, dir.x));
    
    // 归一化沿桥方向
    float t = along / len;
    
    if (t < 0.0 || t > 1.0) return 1000.0;
    
    // 拱形曲线
    float arch = archHeight * sin(t * M_PI_F);
    float bridgeY = arch;
    
    // 桥面
    float bridgeDist = abs(across) - width * 0.5;
    float heightDist = abs(local.y - bridgeY) - width * 0.15;
    
    float shape = max(bridgeDist, heightDist);
    
    // 栏杆
    if (abs(across) > width * 0.35 && abs(across) < width * 0.5) {
        float railHeight = width * 0.3;
        if (local.y > bridgeY && local.y < bridgeY + railHeight) {
            shape = min(shape, -0.001);
        }
    }
    
    // 桥墩 (两端)
    if (t < 0.15 || t > 0.85) {
        float pillarDist = rectSDF(float2(t, local.y), float2(t < 0.5 ? 0.075 : 0.925, bridgeY * 0.5), float2(0.05, bridgeY * 0.5 + 0.02));
        shape = min(shape, pillarDist);
    }
    
    return shape;
}

/// 石阶 SDF
inline float stairsShape(float2 uv, float2 start, float2 end, float width, int stepCount) {
    float2 dir = normalize(end - start);
    float len = length(end - start);
    
    float2 local = uv - start;
    float along = dot(local, dir);
    float across = dot(local, float2(-dir.y, dir.x));
    
    if (abs(across) > width * 0.5) return 1000.0;
    if (along < 0.0 || along > len) return 1000.0;
    
    float shape = 1000.0;
    float stepLen = len / float(stepCount);
    float stepHeight = (end.y - start.y) / float(stepCount);
    
    for (int i = 0; i < stepCount; i++) {
        float stepStart = float(i) * stepLen;
        float stepY = start.y + float(i) * stepHeight;
        
        // 每级台阶
        float2 stepCenter = float2(stepStart + stepLen * 0.5, stepY + stepHeight * 0.3);
        float stepDist = rectSDF(float2(along, local.y + start.y), stepCenter, float2(stepLen * 0.5, stepHeight * 0.3));
        shape = min(shape, stepDist);
    }
    
    return shape;
}

/// 栏杆 SDF
inline float railingShape(float2 uv, float2 start, float2 end, float height, float postSpacing) {
    float2 dir = normalize(end - start);
    float len = length(end - start);
    
    float2 local = uv - start;
    float along = dot(local, dir);
    
    if (along < 0.0 || along > len) return 1000.0;
    
    float shape = 1000.0;
    
    // 横杆
    float railY = height * 0.8;
    float railDist = abs(local.y - railY) - height * 0.05;
    if (along >= 0.0 && along <= len) {
        shape = min(shape, max(railDist, abs(dot(local, float2(-dir.y, dir.x))) - 0.01));
    }
    
    // 立柱
    int postCount = int(len / postSpacing) + 1;
    for (int i = 0; i <= postCount; i++) {
        float postX = float(i) * postSpacing;
        if (postX > len) postX = len;
        
        float2 postCenter = float2(postX, height * 0.4);
        float postDist = rectSDF(float2(along, local.y), postCenter, float2(0.008, height * 0.4));
        shape = min(shape, postDist);
    }
    
    return shape;
}

/// 连接结构数据
struct ConnectionData {
    int type;           // 0=bridge, 1=stairs, 2=railing
    float2 start;
    float2 end;
    float param1;       // width/height
    float param2;       // archHeight/stepCount/postSpacing
};

/// 建筑片段着色器
fragment float4 cangyunBuildingFragmentShader(
    SceneVertexOut in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]],
    constant BuildingData& building [[buffer(1)]]
) {
    // 变换 UV 到建筑局部坐标
    float2 uv = in.uv;
    float2 localUV = (uv - building.position) / building.scale + float2(0.5, 0.0);
    
    // 检查是否在建筑范围内
    if (localUV.x < 0.0 || localUV.x > 1.0 || localUV.y < 0.0 || localUV.y > 1.0) {
        discard_fragment();
    }
    
    // 生成建筑轮廓
    float shape = buildingShape(localUV, building.type, uniforms.time);
    
    if (shape > 0.0) {
        discard_fragment();
    }
    
    // 建筑颜色 (剪影风格)
    float dayFactor = smoothstep(0.2, 0.35, uniforms.timeOfDay) - smoothstep(0.65, 0.8, uniforms.timeOfDay);
    float3 buildingColor = mix(float3(0.08, 0.06, 0.05), float3(0.15, 0.12, 0.1), dayFactor);
    
    // 大气透视
    float atmosphericFactor = 1.0 - building.depth;
    buildingColor = mix(buildingColor, uniforms.fogColor.xyz * 0.5, atmosphericFactor * 0.4);
    
    // 窗户灯光 (夜间)
    float nightFactor = 1.0 - dayFactor;
    float windows = windowPattern(localUV, building.type, uniforms.time);
    float3 windowColor = float3(1.0, 0.8, 0.4);
    buildingColor = mix(buildingColor, windowColor, windows * nightFactor * 0.9);
    
    // 炼丹房烟雾 (特殊效果)
    if (building.type == 2) {
        float2 smokeUV = localUV - float2(0.65, 0.5);
        smokeUV.y -= uniforms.time * 0.1;
        float smoke = fbm2D(smokeUV * 10.0, 3, 2.0, 0.5);
        smoke = smoothstep(0.3, 0.6, smoke) * smoothstep(0.0, 0.2, localUV.y - 0.45);
        smoke *= smoothstep(0.8, 0.5, localUV.y);
        smoke *= smoothstep(0.1, 0.0, abs(localUV.x - 0.65));
        buildingColor = mix(buildingColor, float3(0.6, 0.6, 0.65), smoke * 0.5);
    }
    
    return float4(buildingColor, 1.0);
}

// MARK: - 水体着色器

/// 水面片段着色器
fragment float4 cangyunWaterFragmentShader(
    SceneVertexOut in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]]
) {
    float2 uv = in.uv;
    float time = uniforms.time;
    
    // 水面波纹
    float2 ripple1 = float2(
        sin(uv.x * 25.0 + time * 2.5) * 0.008,
        cos(uv.y * 20.0 + time * 2.0) * 0.008
    );
    float2 ripple2 = float2(
        sin(uv.x * 40.0 - time * 1.5 + uv.y * 10.0) * 0.004,
        cos(uv.y * 35.0 + time * 1.8 - uv.x * 8.0) * 0.004
    );
    float2 ripple = ripple1 + ripple2;
    
    // 水面基础颜色
    float dayFactor = smoothstep(0.2, 0.35, uniforms.timeOfDay) - smoothstep(0.65, 0.8, uniforms.timeOfDay);
    float3 waterDeep = mix(float3(0.1, 0.15, 0.2), float3(0.15, 0.3, 0.4), dayFactor);
    float3 waterShallow = mix(float3(0.2, 0.25, 0.35), float3(0.3, 0.5, 0.6), dayFactor);
    
    // 深度变化
    float depth = fbm2D(uv * 3.0, 2, 2.0, 0.5);
    float3 waterColor = mix(waterDeep, waterShallow, depth);
    
    // 反射 (简化 - 天空颜色)
    float3 skyReflect = mix(float3(0.1, 0.12, 0.18), float3(0.5, 0.6, 0.75), dayFactor);
    float fresnel = pow(1.0 - abs(uv.y - 0.5) * 2.0, 2.0);
    waterColor = mix(waterColor, skyReflect, fresnel * 0.5);
    
    // 高光
    float2 specUV = uv + ripple;
    float specNoise = fbm2D(specUV * 20.0 + float2(time * 0.5, 0), 2, 2.0, 0.5);
    float specular = pow(specNoise, 8.0) * dayFactor * 0.8;
    waterColor += float3(1.0, 0.95, 0.9) * specular;
    
    // 波光粼粼
    float sparkle = pow(valueNoise(uv * 100.0 + float2(time * 2.0, time * 1.5)), 20.0);
    sparkle *= dayFactor;
    waterColor += float3(1.0, 1.0, 0.95) * sparkle * 0.5;
    
    return float4(waterColor, 0.85);
}

/// 瀑布片段着色器 (带水雾和彩虹 Task 7.4)
fragment float4 cangyunWaterfallFragmentShader(
    SceneVertexOut in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]]
) {
    float2 uv = in.uv;
    float time = uniforms.time;
    
    // 瀑布流动
    float2 flowUV = uv;
    flowUV.y += time * 0.8;  // 向下流动
    
    // 水流纹理
    float flow1 = fbm2D(flowUV * float2(5.0, 20.0), 3, 2.0, 0.5);
    float flow2 = fbm2D(flowUV * float2(8.0, 30.0) + float2(0.5, 0), 2, 2.0, 0.5);
    float flow = flow1 * 0.7 + flow2 * 0.3;
    
    // 水流颜色
    float dayFactor = smoothstep(0.2, 0.35, uniforms.timeOfDay) - smoothstep(0.65, 0.8, uniforms.timeOfDay);
    float3 waterWhite = mix(float3(0.7, 0.75, 0.85), float3(0.9, 0.95, 1.0), dayFactor);
    float3 waterBlue = mix(float3(0.3, 0.4, 0.55), float3(0.5, 0.65, 0.8), dayFactor);
    
    float3 waterfallColor = mix(waterBlue, waterWhite, flow);
    
    // 边缘透明
    float edgeAlpha = smoothstep(0.0, 0.1, uv.x) * smoothstep(1.0, 0.9, uv.x);
    
    // 水花飞溅 (底部)
    float splash = smoothstep(0.1, 0.0, uv.y);
    splash *= pow(valueNoise(float2(uv.x * 20.0, time * 5.0)), 2.0);
    waterfallColor = mix(waterfallColor, float3(1.0), splash * 0.5);
    
    // Task 7.4: 瀑布水雾粒子
    // 水雾在瀑布底部和两侧扩散
    float2 mistUV = uv;
    mistUV.y += time * 0.15;  // 水雾缓慢上升
    mistUV.x += sin(time * 2.0 + uv.y * 5.0) * 0.05;  // 水雾飘动
    
    float mistDensity = fbm2D(mistUV * 8.0, 3, 2.0, 0.6);
    // 水雾主要在底部
    float mistMask = smoothstep(0.3, 0.0, uv.y) * smoothstep(-0.1, 0.15, uv.y);
    // 水雾向两侧扩散
    mistMask *= smoothstep(0.6, 0.3, abs(uv.x - 0.5));
    mistDensity *= mistMask;
    
    float3 mistColor = mix(float3(0.8, 0.85, 0.9), float3(0.95, 0.97, 1.0), dayFactor);
    waterfallColor = mix(waterfallColor, mistColor, mistDensity * 0.6);
    
    // Task 7.4: 彩虹效果 (日光下)
    // 彩虹出现在水雾区域，当太阳角度合适时
    float sunAngle = (uniforms.timeOfDay - 0.25) * 2.0 * M_PI_F;
    float sunHeight = sin(sunAngle);
    
    // 彩虹在上午和下午太阳较低时出现
    float rainbowCondition = smoothstep(0.2, 0.4, sunHeight) * smoothstep(0.8, 0.5, sunHeight);
    rainbowCondition *= dayFactor;  // 只在白天
    rainbowCondition *= mistMask;   // 只在水雾区域
    
    if (rainbowCondition > 0.01) {
        // 彩虹弧形
        float2 rainbowCenter = float2(0.5, -0.2);
        float rainbowDist = length(uv - rainbowCenter);
        float rainbowArc = smoothstep(0.02, 0.0, abs(rainbowDist - 0.4));
        
        // 彩虹颜色 (简化的光谱)
        float rainbowT = fract((rainbowDist - 0.35) * 10.0);
        float3 rainbowColor;
        if (rainbowT < 0.14) rainbowColor = float3(1.0, 0.0, 0.0);      // 红
        else if (rainbowT < 0.28) rainbowColor = float3(1.0, 0.5, 0.0); // 橙
        else if (rainbowT < 0.42) rainbowColor = float3(1.0, 1.0, 0.0); // 黄
        else if (rainbowT < 0.56) rainbowColor = float3(0.0, 1.0, 0.0); // 绿
        else if (rainbowT < 0.70) rainbowColor = float3(0.0, 0.5, 1.0); // 青
        else if (rainbowT < 0.84) rainbowColor = float3(0.0, 0.0, 1.0); // 蓝
        else rainbowColor = float3(0.5, 0.0, 1.0);                       // 紫
        
        waterfallColor = mix(waterfallColor, rainbowColor, rainbowArc * rainbowCondition * 0.3);
    }
    
    float alpha = (0.6 + flow * 0.3) * edgeAlpha;
    // 水雾增加透明度
    alpha = max(alpha, mistDensity * 0.4);
    
    return float4(waterfallColor, alpha);
}

// MARK: - 粒子着色器

/// 场景粒子顶点输入
struct SceneParticleVertexIn {
    float2 position [[attribute(0)]];
    float2 velocity [[attribute(1)]];
    float4 color [[attribute(2)]];
    float size [[attribute(3)]];
    float life [[attribute(4)]];
    int type [[attribute(5)]];
};

/// 场景粒子顶点输出
struct SceneParticleVertexOut {
    float4 position [[position]];
    float4 color;
    float life;
    float pointSize [[point_size]];
    int type;
};

/// 场景粒子顶点着色器
vertex SceneParticleVertexOut cangyunParticleVertexShader(
    SceneParticleVertexIn in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]]
) {
    SceneParticleVertexOut out;
    
    // 转换到 NDC
    float2 ndc = in.position * 2.0 - 1.0;
    ndc.y = -ndc.y;
    
    out.position = float4(ndc, 0.0, 1.0);
    out.color = in.color;
    out.life = in.life;
    out.pointSize = in.size * (1.0 - in.life * 0.3);
    out.type = in.type;
    
    return out;
}

/// 场景粒子片段着色器
fragment float4 cangyunParticleFragmentShader(
    SceneParticleVertexOut in [[stage_in]],
    float2 pointCoord [[point_coord]],
    texture2d<float> spriteTexture [[texture(0)]]
) {
    constexpr sampler s(address::clamp_to_edge, filter::linear);

    // pointCoord: 0..1，直接作为 sprite uv
    float4 sprite = spriteTexture.sample(s, pointCoord);

    // 仍保留圆形衰减（让边缘更柔）
    float dist = length(pointCoord - 0.5) * 2.0;
    float radial = 1.0 - smoothstep(0.8, 1.0, dist);

    float3 color = in.color.rgb * sprite.rgb;
    float alpha = sprite.a * radial;

    // 轻微发光
    float glow = exp(-dist * 2.0);
    color += in.color.rgb * glow * 0.35;

    alpha *= in.color.a * (1.0 - in.life);
    return float4(color, alpha);
}

// MARK: - NPC 着色器

/// NPC 剪影生成
inline float npcSilhouette(float2 uv, int activity, float animPhase) {
    float shape = 1000.0;
    
    // 头部
    float headY = 0.85;
    float headR = 0.06;
    float headDist = length(uv - float2(0.5, headY)) - headR;
    shape = min(shape, headDist);
    
    // 身体
    if (activity == 0) {
        // 站立
        shape = min(shape, rectSDF(uv, float2(0.5, 0.55), float2(0.08, 0.2)));
        // 腿
        float legSwing = sin(animPhase * 6.28) * 0.02;
        shape = min(shape, rectSDF(uv, float2(0.46 + legSwing, 0.2), float2(0.025, 0.15)));
        shape = min(shape, rectSDF(uv, float2(0.54 - legSwing, 0.2), float2(0.025, 0.15)));
    }
    else if (activity == 1) {
        // 打坐
        shape = min(shape, rectSDF(uv, float2(0.5, 0.45), float2(0.1, 0.12)));
        // 盘腿
        shape = min(shape, rectSDF(uv, float2(0.5, 0.3), float2(0.15, 0.05)));
        // 呼吸起伏
        float breath = sin(animPhase * 6.28) * 0.01;
        headY += breath;
    }
    else if (activity == 2) {
        // 练剑
        shape = min(shape, rectSDF(uv, float2(0.5, 0.55), float2(0.08, 0.2)));
        // 腿 (弓步)
        shape = min(shape, rectSDF(uv, float2(0.4, 0.2), float2(0.03, 0.15)));
        shape = min(shape, rectSDF(uv, float2(0.6, 0.25), float2(0.03, 0.12)));
        // 手臂和剑
        float swordAngle = sin(animPhase * 6.28) * 0.5;
        float2 swordEnd = float2(0.5 + cos(swordAngle) * 0.25, 0.6 + sin(swordAngle) * 0.15);
        // 简化剑为线段
        float2 swordStart = float2(0.55, 0.6);
        float2 swordDir = normalize(swordEnd - swordStart);
        float2 toPoint = uv - swordStart;
        float proj = clamp(dot(toPoint, swordDir), 0.0, 0.2);
        float swordDist = length(toPoint - swordDir * proj) - 0.01;
        shape = min(shape, swordDist);
    }
    
    return shape;
}

/// NPC 片段着色器
fragment float4 cangyunNPCFragmentShader(
    SceneVertexOut in [[stage_in]],
    constant CangyunSceneUniforms& uniforms [[buffer(0)]],
    constant float4& npcData [[buffer(1)]]  // x=posX, y=posY, z=activity, w=animPhase
) {
    float2 uv = in.uv;
    
    // 变换到 NPC 局部坐标
    float2 npcPos = npcData.xy;
    float scale = 0.08;
    float2 localUV = (uv - npcPos) / scale + float2(0.5, 0.0);
    
    if (localUV.x < 0.0 || localUV.x > 1.0 || localUV.y < 0.0 || localUV.y > 1.0) {
        discard_fragment();
    }
    
    int activity = int(npcData.z);
    float animPhase = npcData.w;
    
    float shape = npcSilhouette(localUV, activity, animPhase);
    
    if (shape > 0.0) {
        discard_fragment();
    }
    
    // NPC 颜色 (剪影)
    float dayFactor = smoothstep(0.2, 0.35, uniforms.timeOfDay) - smoothstep(0.65, 0.8, uniforms.timeOfDay);
    float3 npcColor = mix(float3(0.05, 0.04, 0.03), float3(0.12, 0.1, 0.08), dayFactor);
    
    return float4(npcColor, 1.0);
}

// MARK: - 后处理着色器

/// 暗角后处理
fragment float4 cangyunVignetteFragmentShader(
    SceneVertexOut in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant float& intensity [[buffer(0)]]
) {
    float2 uv = in.uv;
    float4 color = sceneTexture.sample(textureSampler, uv);
    
    // 暗角
    float2 center = uv - 0.5;
    float vignette = 1.0 - dot(center, center) * intensity * 2.0;
    vignette = smoothstep(0.0, 1.0, vignette);
    
    color.rgb *= vignette;
    
    return color;
}

/// 泛光提取
fragment float4 cangyunBloomExtractFragmentShader(
    SceneVertexOut in [[stage_in]],
    texture2d<float> sceneTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant float& threshold [[buffer(0)]]
) {
    float4 color = sceneTexture.sample(textureSampler, in.uv);
    
    float brightness = dot(color.rgb, float3(0.2126, 0.7152, 0.0722));
    float contribution = max(0.0, brightness - threshold);
    
    return float4(color.rgb * contribution, 1.0);
}

struct SwordArtPoint { float4 position, normal, color, detail; };
// veil.x: 1 when the stag's textures hold a White Stag that veils what lies behind it, 0 when there is none.
struct SwordArtFrame { float4x4 viewProjection, model; float4 eyeAlpha, flow, viewport, veil; };
struct SwordArtVarying {
    // Invariant, so that every sword pipeline puts a vertex at the same depth: the White Stag's pass tests its surface
    // against the depth that surface left through another pipeline.
    float4 position [[position, invariant]];
    float3 world;
    float4 normal, color, detail;
};

vertex SwordArtVarying swordArtVertex(uint id [[vertex_id]], device const SwordArtPoint* points [[buffer(0)]],
                                      constant SwordArtFrame& f [[buffer(1)]]) {
    SwordArtPoint v = points[id];
    float4 world = f.model * v.position;
    float3 normal = v.normal.w < 0 ? v.normal.xyz : (f.model * float4(v.normal.xyz,0)).xyz;
    return {f.viewProjection * world, world.xyz, float4(normal,v.normal.w),
            float4(v.color.rgb,v.color.a*f.eyeAlpha.w), v.detail};
}

static float swordNoise(float3 p) {
    float3 i = floor(p), t = fract(p);
    t = t*t*(3.0-2.0*t);
    float base = dot(i,float3(1,89,157));
    float4 offsets = float4(0,1,89,90);
    float4 a = fract(sin(base+offsets)*18463.385);
    float4 b = fract(sin(base+157+offsets)*18463.385);
    float4 h = mix(a,b,t.z);
    return mix(mix(h.x,h.y,t.x),mix(h.z,h.w,t.x),t.y);
}
static float swordFbm(float3 p) {
    float3 q = p.yzx*2.09+float3(1.7,-0.8,3.9);
    return .56*swordNoise(p)+.29*swordNoise(q)+.15*swordNoise(q.zxy*2.04+2.1);
}
static float swordLine(float coordinate,float halfWidth,float feather) {
    return 1-smoothstep(halfWidth,halfWidth+feather,abs(coordinate));
}
struct SwordShade { float3 color; float opacity; float3 emission; };

static SwordShade shadeSword(SwordArtVarying v,constant SwordArtFrame& f,texture2d<float> background) {
    float kind=v.normal.w, t=f.flow.x;
    float3 view=normalize(f.eyeAlpha.xyz-v.world), light=normalize(float3(-.56,.80,.38));
    float3 base=v.color.rgb;
    SwordShade s = {base,v.color.a,base*.72};
    if (kind < -.5) {
        // Integrate a bounded ellipsoid along the view ray. Its density lives in moving world space.
        float2 plane=v.normal.xy;
        float interval=sqrt(saturate(1-dot(plane,plane)));
        float3 center=v.detail.xyz;
        float r=max(.01,v.detail.w);
        float3 sampleOrigin=(v.world-center)/r + center*1.21 - float3(f.flow.y,.17,f.flow.z)*t*.29;
        float trans=1, radiance=0;
        float backlight=pow(saturate(dot(-view,light)),3.0);
        for (int k=0;k<5;k++) {
            float z=(.8-.4*float(k))*interval;
            float3 p=sampleOrigin+view*z+v.normal.z*.21;
            // Density stretches in the prevailing wind. Low wisps stay
            // cool and their thin edges catch the sky.
            float3 curl=float3(.24*sin(4*p.y+t),.16*cos(3*p.z-.85*t),.19*sin(3*p.x+t));
            float field=swordFbm(p*float3(1.86,3.34,2.17)+curl);
            float boundary=saturate(1-dot(plane,plane)-z*z);
            float rho=smoothstep(.32,.75,field+.18*boundary)*sqrt(boundary);
            float scatter=(1-exp(-rho*interval*.83))*trans;
            radiance+=scatter*(.68+.54*field+.22*z);
            trans-=scatter;
        }
        s.opacity*=1-trans;
        float thin=trans*(1-trans);
        s.color=base*(.56+.43*radiance/max(.001,1-trans))+float3(.61,.86,.94)*thin*(.46+backlight);
        s.emission=float3(0);
    } else if (kind < .5) {
        s.color=base*(.91+.35*v.color.a);
    } else if (kind < 2.5 || (kind > 6.5 && kind < 7.5)) {
        float3 n=normalize(v.normal.xyz);
        n=faceforward(n,-view,n);
        float diffuse=saturate(dot(n,light));
        float rim=pow(1-saturate(dot(n,view)),2.1);
        if (kind < 1.5) {
            float shine=pow(saturate(dot(n,normalize(light+view))),64);
            s.color=base*(.55+.57*diffuse)+float3(.81,.90,.98)*shine*.82;
            s.emission=float3(0);
        } else if (kind < 2.5) {
            // Pearlescent hairs and traveling veins are fixed to the running stag's skinned surface. It is a spirit,
            // not a statue: faint where it faces the lens, bright at its rim and in its veins.
            float3 p=v.detail.xyz;
            float grain=swordFbm(p*float3(6,9,3)+float3(0,0,-t*1.9));
            float phase=9*p.z+5*p.y+grain*5.5-t*3.1;
            float veins=pow(saturate(.5+.5*cos(phase)),13.0)*(.38+.62*grain);
            float pigment=saturate(dot(base,float3(.28,.58,.14))*1.5);
            float comb=swordNoise(p*float3(30,54,7)+float3(0,2*grain,-t));
            float coat=.20*smoothstep(.32,.84,comb)*(1-rim);
            float gold=smoothstep(1.25,1.79,p.y)*(.4+.6*grain);
            float3 sheen=mix(float3(.60,.88,1.),float3(1.,.83,.45),gold);
            s.color=base*(.53+.32*diffuse+coat)+pigment*(sheen*(.88*rim+.46*veins));
            s.opacity*=.62+.30*rim+.08*veins;
            s.emission=pigment*sheen*(1.28*rim+.61*veins)+base*.17;
        } else {
            float2 uv=v.detail.xy;
            float middle=uv.y*2-1;
            float lateral=abs(fract(uv.x*7.2-abs(middle)*.61+v.detail.z*.3)-.5);
            float main=swordLine(middle,.021,max(.018,fwidth(middle)));
            float small=(1-smoothstep(.008,.080,lateral))*smoothstep(.03,.33,abs(middle));
            float edge=pow(abs(middle),5.0);
            float through=pow(saturate(dot(-n,light)),1.7);
            float3 transmitted=float3(.79,.62,.19)*through*(1-.57*small);
            s.color=base*(.48+.49*diffuse+.12*small)+float3(.56,.66,.29)*(main*.54+edge*.21)+rim*.17+transmitted;
            s.emission=base*(.08+.45*main+.25*edge)+.18*transmitted;
        }
    } else if (kind < 3.5) {
        float u=v.detail.x, across=v.detail.y;
        float sheath=pow(saturate(1-abs(across)),1.65);
        float end=smoothstep(0,.07,u)*(1-smoothstep(.89,1.0,u));
        if (v.detail.w > .5) {
            // A darker band laid behind a light stroke, soft at its edges, so the light reads against a bright sky.
            s.opacity*=end*sheath*.9;
            s.emission=float3(0);
        } else {
            float3 q=float3(u*5.7,v.detail.z,t*2.4);
            float curl=(swordNoise(q)-.5)*.19;
            float aa=clamp(fwidth(across)*.60,.025,.47);
            float core=swordLine(across-curl,.16,aa+.07);
            float wire=swordLine(abs(across-curl)-(.48+.10*sin(u*16+v.detail.z)),.025,aa+.024);
            float grain=swordNoise(float3(u*34-t*9,v.detail.z,2.1));
            float silk=swordLine(across-curl*.66+.27+.12*sin(u*11-t*5+v.detail.z),.022,aa+.04);
            s.opacity*=end*saturate(.80*core+.40*wire*(.38+.62*grain)+.32*sheath+.23*silk);
            s.color=mix(base,float3(.96,.99,1),core*.38)*(.86+.36*core);
            s.emission=mix(base,s.color,.25)*(core*1.52+.52*wire+.20*sheath+.29*silk);
        }
    } else if (kind < 4.5) {
        float2 art=v.detail.xy;
        float3 n=cross(dfdx(v.world),dfdy(v.world));
        n*=rsqrt(max(1e-12,dot(n,n)));
        n=faceforward(n,-view,n);
        float3 water=v.world*float3(5.7,9.2,6.8)+float3(-t*3.5,t*.43,t*2.7);
        float chatter=swordFbm(water);
        float ripple=sin(art.x*52-t*9+chatter*4);
        n=normalize(n+float3(.10*ripple,.055*chatter,.096*sin(water.y+chatter*3)));
        float fresnel=.12+.70*pow(1-saturate(dot(n,view)),3.0);
        float2 inv=f.viewport.zw;
        float2 extent=f.viewport.xy*inv;
        float2 uv=v.position.xy*inv+n.xz*(.0025+.003*saturate(art.y))*extent;
        constexpr sampler scene(address::clamp_to_edge,filter::linear);
        float3 behind=background.sample(scene,clamp(uv,inv*.5,extent-inv*.5)).rgb;
        // A porous lip rides above a translucent wall. The long
        // striations run with the breaker, on both sides of the blade.
        float crest=smoothstep(.35,.99,art.y);
        float lace=swordNoise(float3(art.x*43-t*11,art.y*17+chatter*2,v.detail.z));
        float foam=smoothstep(.63,.90,crest*.62+chatter*.43+.15*lace+.06*ripple);
        float caustic=swordLine(ripple+.4*sin(art.y*24+t*3),.045,.15+min(.36,fwidth(ripple)));
        float sun=pow(saturate(dot(n,normalize(light+view))),40.0);
        float3 reflected=mix(float3(.046,.31,.39),float3(.55,.83,.80),saturate(n.y*.5+.5));
        float3 foamLight=float3(.74,.92,.91)*foam*(.51+.32*lace);
        float lip=swordLine(art.y-.88+.061*sin(art.x*29.-t*9.)+.09*(chatter-.5),.013,.035+fwidth(art.y));
        foamLight+=float3(.56,.79,.76)*lip*(.52+.45*lace);
        s.color=mix(behind*float3(.46,.81,.85),reflected,fresnel)+foamLight+float3(.43,.84,.85)*(.31*caustic+sun);
        s.opacity*=saturate(.61+.29*fresnel+.42*foam);
        s.emission=foamLight*(.40*foam+.16)+float3(.56,.83,.85)*(.11*caustic+.62*sun);
    } else if (kind < 5.5) {
        // The steel's wake: a thin hot band along the edge's path, brightest at its newest end and combed into
        // streaks along the cut, over a faint veil where the rest of the blade passed.
        float age=v.detail.x, across=saturate(v.detail.y), glow=v.color.a;
        float edge=pow(across,5.0);
        float tail=pow(1-age,2.2);
        float combed=.62+.38*swordNoise(float3(across*23.0,age*2.2+v.detail.z,3.7));
        float hot=edge*tail;
        s.opacity=saturate(glow*tail*smoothstep(0.0,.22,across)*(.05+.95*edge)*combed);
        s.color=mix(base,float3(1),saturate(1.35*hot))*(1+2.4*hot*hot);
        s.emission=s.color*(.30+1.5*hot)*glow;
    } else if (kind < 6.5) {
        // A landed blow's flash, facing the lens: a white-hot core, a tinted halo and four thin rays turned by the
        // form's seed. Everything falls to nothing at the quad's inscribed circle.
        float2 q=v.detail.xy;
        float r=length(q), spin=v.detail.z, strength=v.color.a;
        float2 ray=float2(cos(spin)*q.x+sin(spin)*q.y,cos(spin)*q.y-sin(spin)*q.x);
        // Keep a round core even at maximum exposure. Equal pairs of broad
        // rays merge into a square after bloom. A long primary and a finer
        // secondary lobe share a radial taper, with pixel-width filtering.
        float fall=1.-smoothstep(.36,1.,r);
        float core=exp(-dot(q,q)*58.)*fall;
        float halo=exp(-dot(q,q)*6.4)*fall;
        float2 width=max(float2(.012,.018),.68*fwidth(ray));
        float2 line=exp(-abs(ray)/width);
        float rays=(line.y*exp(-2.7*abs(ray.x))+.42*line.x*exp(-5.6*abs(ray.y)))*fall;
        s.opacity=saturate(strength*(.78*core+.23*halo+.65*rays));
        s.color=mix(base,float3(1),saturate(.92*core+.24*rays));
        s.emission=mix(base,float3(1),core)*(1.28*core+.48*halo+.76*rays)*strength;
    } else if (kind > 7.5 && kind < 8.5) {
        // Air and dust running out over the court from a landed blow: a soft bright front, sharper on its outer side,
        // with a faint wash behind it, broken into broad gusts. The gusts are sampled round a circle so the ring has no
        // seam.
        float around=v.detail.x*6.283185, across=v.detail.y, alpha=v.color.a;
        float front=smoothstep(-.10,.62,across)*(1-smoothstep(.62,1.0,across));
        float wash=smoothstep(-1.0,.40,across)*(1-smoothstep(.40,.90,across));
        float gust=swordFbm(float3(cos(around)*4.6,sin(around)*4.6,v.detail.z+across*.9));
        gust=.12+.88*smoothstep(.44,.62,gust);
        s.opacity=saturate(alpha*(.42*front*front+.12*wash)*gust);
        s.color=mix(base,float3(1),.30*front);
        s.emission=s.color*(.75*front*front+.10*wash)*alpha*gust;
    } else if (kind > 10.5) {
        // The two halves of the descending pillar carry a continuous
        // turbulent current. The seam brightens only where it opens.
        float azimuth = M_PI_F * v.detail.x * v.detail.z;
        float along = v.detail.y, split = v.detail.w;
        float3 uvw = float3(3.2*cos(azimuth),3.2*sin(azimuth),along*5.2-t*3.1);
        float eddy = swordFbm(uvw);
        float filament = sin(azimuth*6.0 + 4.3*eddy + along*4.0 - t*1.83);
        float aa = clamp(fwidth(filament),.035,.34);
        float current = swordLine(filament,.053,aa+.13)*smoothstep(.34,.70,eddy);
        float lip = (1.-smoothstep(.0,.09,min(v.detail.x,1.-v.detail.x)))*sqrt(split);
        float grazing = pow(1.-abs(dot(normalize(v.normal.xyz),view)),2.);
        float3 amber = float3(1,.57,.13);
        float fade = smoothstep(0.,.12,along)*(1.-smoothstep(.86,1.,along));
        s.opacity *= (.26+.52*grazing+.08*eddy+.43*current)*fade;
        s.color = base*(.39+.68*eddy) + amber*(1.1*current+lip) + float3(.32,.21,.35)*grazing;
        s.emission = .37*base*eddy + amber*(1.23*current+.81*lip);
    } else if (kind > 9.5) {
        // Sunlight on the court through leaves that are still shaking: a soft pool broken by moving leaf shadows.
        float2 q=v.detail.xy;
        float pool=1-smoothstep(.35,1.0,length(q));
        float2 offset=float2(sin(t*3+v.detail.z),cos(t*2.6+v.detail.z))*.15;
        float leaves=swordFbm(float3((q+offset)*float2(3.2,2.1)+v.detail.z,t*.7));
        float vein=sin(9.*q.x-5.*q.y+v.detail.z+1.5*leaves);
        float gap=smoothstep(-.32,.42,vein);
        float lit=pool*smoothstep(.40,.61,leaves)*(.48+.52*gap);
        s.opacity=saturate(v.color.a*lit*.9);
        s.color=mix(base,float3(1.,.64,.19),saturate(1.-gap));
        s.emission=s.color*lit*.63*v.color.a;
    } else if (kind > 8.5) {
        float3 n=faceforward(normalize(v.normal.xyz),-view,normalize(v.normal.xyz));
        float theta=v.detail.x*6.283185, section=v.detail.y*6.283185;
        float3 p=float3(cos(theta)*3.2,sin(theta)*3.2,cos(section)*1.4+sin(section)*.6+t*.38);
        float turbulence=swordFbm(p*2.2);
        float fissure=sin(theta*6 + 1.59*sin(section+theta*3)+turbulence*4.1-t*.41);
        float seam=swordLine(fissure,.048,.077+min(.15,fwidth(fissure)));
        float hot=seam*smoothstep(.26,.68,turbulence)+.48*pow(saturate(sin(section-.2)),6.0)*turbulence;
        float rim=pow(1-saturate(dot(n,view)),2.4);
        float3 ash=mix(float3(.13,.14,.19),float3(.42,.35,.43),turbulence)*(.68+.42*saturate(dot(n,light)));
        float split=smoothstep(.02,.36,v.detail.w)*(1-smoothstep(.36,1.0,v.detail.w));
        float exposed=split*smoothstep(.59,.94,abs(sin(theta)))*(.25+.75*turbulence);
        hot+=exposed;
        s.color=ash+float3(1,.59,.19)*hot+float3(.38,.35,.53)*rim*.8;
        s.opacity*=.65+.30*smoothstep(.21,.71,turbulence);
        s.emission=float3(1,.50,.15)*hot*1.85+float3(.31,.28,.51)*rim*.36;
    }
    return s;
}

// Light adds itself to the picture; matter covers what is behind it. Sparks, light strokes, the steel's wake,
// flashes, rings and dapples are light. Smoke, steel, the stag, water, leaves, the storm's torus and the dark bands
// behind strokes are matter.
static float swordAdditive(float kind, float4 detail) {
    if (kind > -.5 && kind < .5) return 1;
    if (kind > 2.5 && kind < 3.5) return detail.w > .5 ? 0 : 1;
    if (kind > 4.5 && kind < 6.5) return 1;
    if (kind > 7.5 && kind < 8.5) return 1;
    if (kind > 10.5) return .63;
    if (kind > 9.5) return 1;
    return 0;
}
// Whether a fragment lies behind the White Stag's nearest surface at its pixel. Its own fragments, drawn through other
// pipelines from the same invariant positions, are not behind it; the depth it left is also pushed back a little
// (SwordArtRenderer.stagDepthBias) for a library compiled without invariance preserved.
static bool swordBehindStag(SwordArtVarying v, depth2d<float> stagDepth) {
    return v.position.z > stagDepth.read(uint2(v.position.xy));
}
// How much of a fragment reaches the picture past the White Stag: what lies behind the stag's nearest surface shows
// through it as much as the stag leaves uncovered there, and what lies before it, all of it.
static float swordStagVeil(SwordArtVarying v, constant SwordArtFrame& f, depth2d<float> stagDepth,
                           texture2d<float> stagCover) {
    if (f.veil.x < .5 || !swordBehindStag(v, stagDepth)) return 1;
    return 1 - stagCover.read(uint2(v.position.xy)).r;
}
// Premultiplied: the colour carries its own coverage, and the alpha says how much of the picture behind it covers.
// Veiled by the stag, both scale alike, so light behind it adds less and matter behind it covers less.
fragment float4 swordArtFragment(SwordArtVarying v [[stage_in]],constant SwordArtFrame& frame [[buffer(0)]],
                                 texture2d<float> background [[texture(0)]],depth2d<float> stagDepth [[texture(1)]],
                                 texture2d<float> stagCover [[texture(2)]]) {
    SwordShade s=shadeSword(v,frame,background);
    float4 shown=float4(s.color*s.opacity,s.opacity*(1-swordAdditive(v.normal.w,v.detail)));
    return shown*swordStagVeil(v,frame,stagDepth,stagCover);
}
fragment float4 swordArtEmission(SwordArtVarying v [[stage_in]],constant SwordArtFrame& frame [[buffer(0)]],
                                 texture2d<float> background [[texture(0)]],depth2d<float> stagDepth [[texture(1)]],
                                 texture2d<float> stagCover [[texture(2)]]) {
    // Black smoke and the non-emissive half of the refracted water make no contribution to bloom.
    if(v.normal.w < -.5) return float4(0);
    float veil=1;
    if (v.normal.w > 1.5 && v.normal.w < 2.5) {
        // The stag glows from its nearest surface only, as the picture shows it; the far side it hides adds nothing.
        if (frame.veil.x > .5 && swordBehindStag(v,stagDepth)) discard_fragment();
    } else {
        veil=swordStagVeil(v,frame,stagDepth,stagCover);
    }
    SwordShade s=shadeSword(v,frame,background);
    return float4(s.emission*s.opacity*frame.flow.w*veil,0);
}
// The White Stag's nearest surface over the picture, where the world, the heroine and her steel do not stand before
// it, and how much of what lies behind it the stag covers there.
struct SwordStagShown { float4 picture [[color(0)]]; float4 cover [[color(1)]]; };
fragment SwordStagShown swordStagFragment(SwordArtVarying v [[stage_in]],constant SwordArtFrame& frame [[buffer(0)]],
                                          texture2d<float> background [[texture(0)]],
                                          depth2d<float> sceneDepth [[texture(1)]]) {
    if (v.position.z > sceneDepth.read(uint2(v.position.xy))) discard_fragment();
    SwordShade s=shadeSword(v,frame,background);
    return {float4(s.color*s.opacity,s.opacity),float4(s.opacity,0,0,0)};
}
// A landed blow: where its bloom centres in the picture (0 to 1, y down), its gain and the picture's aspect; its
// colour and how far it lifts the glow's ceiling.
struct SwordFlare { float4 centre; float4 tint; };
fragment float4 swordGlowComposite(PostProcessVertexOut3D in [[stage_in]],texture2d<float> mask [[texture(0)]],
        sampler linearSampler [[sampler(0)]],constant ContentRect& picture [[buffer(1)]],
        constant SwordFlare& flare [[buffer(2)]]) {
    float3 energy=mask.sample(linearSampler,inPicture(pictureUV(in.texCoord,picture),picture)).rgb;
    // Compress the light mask by its peak channel so overlapping
    // filaments retain their hue around a white contact.
    float peak=max(energy.r,max(energy.g,energy.b));
    float3 glow=(.53+.22*flare.tint.w)*energy*(1.55/(1+1.55*peak));
    // For a couple of frames the blow washes the picture around the contact, a quarter of its height across.
    float2 d=(in.texCoord-flare.centre.xy)*float2(flare.centre.w,1);
    float wash=flare.centre.z*exp(-dot(d,d)/(2*.25*.25));
    return float4(glow+flare.tint.rgb*wash,0);
}
// Darkens what is already drawn by the blend colour; the fragment's own output takes no part.
fragment float4 swordWorldDim() { return float4(0); }

struct WolfPoint { float4 position,normal,left,right,alert,lunge; };
struct WolfFrame { float4x4 projection,model; float4 eye,pose,sunLocal; };
struct WolfSurface { float4 clip [[position]]; float3 world,normal; float2 uv; };
struct WolfGround { float4 clip [[position]]; float2 uv; };
static float3 wolfDeform(WolfPoint p,float4 w) {
    return p.position.xyz+p.left.xyz*w.x+p.right.xyz*w.y+p.alert.xyz*w.z+p.lunge.xyz*w.w;
}
vertex WolfSurface wolfSurfaceVertex(uint id [[vertex_id]], device const WolfPoint *v [[buffer(0)]],
                                      constant WolfFrame& f [[buffer(1)]]) {
    WolfPoint p=v[id];float4 world=f.model*float4(wolfDeform(p,f.pose),1);
    return {f.projection*world,world.xyz,(f.model*float4(p.normal.xyz,0)).xyz,float2(p.left.w,p.right.w)};
}
fragment float4 wolfFurFragment(WolfSurface v [[stage_in]],constant WolfFrame& f [[buffer(0)]],
            texture2d<float> albedo [[texture(0)]],texture2d<float> norms [[texture(1)]],texture2d<float> orm [[texture(2)]], constant SwordLamps& lamps [[buffer(7)]]) {
    constexpr sampler s(address::repeat,filter::linear,mip_filter::linear,max_anisotropy(8));
    float3 n=normalize(v.normal),dx=dfdx(v.world),dy=dfdy(v.world);
    float2 du=dfdx(v.uv),dv=dfdy(v.uv);
    float3 t=cross(dy,n)*du.x+cross(n,dx)*dv.x,b=cross(dy,n)*du.y+cross(n,dx)*dv.y;
    float sz=max(dot(t,t),dot(b,b));
    float3 map=norms.sample(s,v.uv).xyz*2-1;
    if(sz>1e-12) n=normalize(n*map.z+(t*map.x+b*map.y)*rsqrt(sz));
    float3 V=normalize(f.eye.xyz-v.world),L=normalize(float3(-.83,.46,.54));
    n=faceforward(n,-V,n);
    float3 base=albedo.sample(s,v.uv).rgb;
    float3 channels=orm.sample(s,v.uv).rgb;
    float hemi=saturate(.5*n.y+.5);
    float3 lit=mix(float3(.30,.28,.27),float3(.72,.79,.84),hemi)*(.79+.21*channels.r)
                +saturate(dot(n,L))*float3(1.68,1.44,1.17);
    float rim=pow(1-saturate(dot(V,n)),3.2)*.07;
    float glint=pow(saturate(dot(normalize(L+V),n)),mix(42.,9.,channels.g))*.08;
    return float4(pow(max(base*(lit+swordIncident(v.world,n,lamps)) + glint*.35+rim*sqrt(base),0.0),float3(1./2.2)),1);
}
vertex float4 wolfSilhouetteVertex(uint id [[vertex_id]],device const WolfPoint *v [[buffer(0)]],constant WolfFrame& f [[buffer(1)]]) {
    float3 p=wolfDeform(v[id],f.pose);
    float2 xz=p.xz-p.y*f.sunLocal.xz/max(.15,f.sunLocal.y);
    return float4(xz.x/3.,-xz.y/3.,0,1);
}
fragment float wolfSilhouetteFragment() { return 1.; }
vertex WolfGround wolfGroundVertex(uint id [[vertex_id]],constant WolfFrame& f [[buffer(1)]]) {
    const float2 uv[6]={float2(0,0),float2(1,0),float2(0,1),float2(0,1),float2(1,0),float2(1,1)};
    float2 p=(uv[id]*2-1)*3.;
    return {f.projection*f.model*float4(p.x,.009,p.y,1),uv[id]};
}
fragment float4 wolfGroundFragment(WolfGround v [[stage_in]],texture2d<float> map [[texture(0)]]) {
    constexpr sampler s(address::clamp_to_edge,filter::linear);
    float shade=0;
    for(int j=-1;j<=1;++j) for(int i=-1;i<=1;++i) shade+=map.sample(s,v.uv+float2(i,j)*.0028).r;
    return float4(.070,.083,.10,shade*(.31/9.));
}
