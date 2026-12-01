#include <metal_stdlib>
#include "SwordLighting.metalh"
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
    float2 lidTravel [[attribute(6)]];
};

/// 角色顶点输出
struct CharacterVertexOut {
    float4 position [[position]];
    float3 worldPosition;
    float3 worldNormal;
    float3 worldTangent;
    float3 worldBitangent;
    float2 uv;
    float3 viewDirection;
};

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
    float2 padding;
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
    depth2d<float> shadowMap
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

    constexpr sampler ds(address::clamp_to_edge, filter::linear);
    float occlusion = 0.0;
    float w = 0.0;
    // 3x3 PCF
    for (int y = -1; y <= 1; y++) {
        for (int x = -1; x <= 1; x++) {
            float2 duv = float2(float(x), float(y)) * s.texelSize;
            float sd = shadowMap.sample(ds, uv + duv);
            occlusion += step(sd + s.bias, depth);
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

// DCC-authored meshes share CharacterVertex for every surface. Rest/inverse
// bind transforms and four normalised weights come from the exported armature.
vertex CharacterVertexOut authoredCharacterVertexShader(
    CharacterVertexIn in [[stage_in]],
    constant CharacterUniforms& uniforms [[buffer(1)]],
    device const float4x4* bones [[buffer(2)]]
) {
    float4x4 skin = bones[in.boneIndices.x] * in.boneWeights.x
                  + bones[in.boneIndices.y] * in.boneWeights.y
                  + bones[in.boneIndices.z] * in.boneWeights.z
                  + bones[in.boneIndices.w] * in.boneWeights.w;
    float phase = fmod(uniforms.time, 4.65);
    float blink = smoothstep(2.52, 2.61, phase) * (1.0 - smoothstep(2.64, 2.80, phase));
    float4 posed = skin * float4(in.position + float3(0, in.lidTravel * blink), 1);
    if (uniforms.groundContact > 0.5) posed.y = max(posed.y, .008);
    float4 world = uniforms.modelMatrix * posed;
    float3 normal = normalize(uniforms.normalMatrix * (skin * float4(in.normal,0)).xyz);
    float3 tangent = normalize(uniforms.normalMatrix * (skin * float4(in.tangent.xyz,0)).xyz);
    CharacterVertexOut out;
    out.position = uniforms.viewProjectionMatrix * world;
    out.worldPosition = world.xyz;
    out.worldNormal = normal; out.worldTangent = tangent;
    out.worldBitangent = cross(normal,tangent) * in.tangent.w;
    out.uv = in.uv;
    out.viewDirection = normalize(uniforms.cameraPosition-world.xyz);
    return out;
}

struct CharacterSurfaceUniforms {
    float3 color;
    float metallic;
    float roughness;
    uint surface;
    uint hasDetail;
    float cloudDissolve;
};

// A continuous field in world metres erodes both the lit figure and her cast shadow.
inline void cloudCoverage(float3 p, float amount) {
    if (amount <= 0) return;
    float folds = .50 + .22*sin(9.3*p.y + 5.2*p.x) + .16*cos(13.1*p.z - 4.7*p.y)
                       + .10*sin(21*p.x + 16*p.z + 7*p.y);
    if (folds < amount) discard_fragment();
}

inline void cutHairTips(uint kind, float alpha) {
    if (kind == 2 && alpha < 0.40) discard_fragment();
}

fragment void authoredCharacterDepthCoverage(
    CharacterVertexOut in [[stage_in]], constant CharacterSurfaceUniforms& surface [[buffer(4)]],
    texture2d<float> albedo [[texture(0)]], sampler imageSampler [[sampler(0)]]
) {
    cloudCoverage(in.worldPosition, surface.cloudDissolve);
    if (surface.surface == 2) cutHairTips(surface.surface, albedo.sample(imageSampler, in.uv).a);
}

fragment float4 authoredCharacterFragmentShader(
    CharacterVertexOut in [[stage_in]],
    constant LightingUniforms& lighting [[buffer(0)]],
    constant CharacterSurfaceUniforms& surface [[buffer(4)]],
    constant ShadowUniforms& shadow [[buffer(3)]], depth2d<float> shadowMap [[texture(5)]],
    constant ShadowUniforms& scenery [[buffer(5)]], depth2d<float> terrainShadow [[texture(6)]],
    texture2d<float> daylightSky [[texture(7)]],
    texture2d<float> detailMap [[texture(1)]],
    texture2d<float> albedoMap [[texture(0)]], sampler imageSampler [[sampler(0)]],
    constant SwordLamps& lamps [[buffer(7)]]) {
    cloudCoverage(in.worldPosition, surface.cloudDissolve);
    float4 sampleColor = albedoMap.sample(imageSampler,in.uv);
    cutHairTips(surface.surface, sampleColor.a);
    float3 albedo = surface.color * sampleColor.rgb;
    float3 V = normalize(in.viewDirection);
    // Double-sided silk, groom and skin share the DCC's smooth normals.
    // Orient the visible surface toward the camera independently of winding.
    float3 normal = normalize(in.worldNormal);
    float3 N = faceforward(normal, -V, normal);
    float roughness = clamp(surface.roughness,.18,.95);
    if (surface.hasDetail != 0) {
        float3 packed = detailMap.sample(imageSampler, in.uv).rgb;
        float2 xy = clamp(packed.rg * 2 - 1, -.80, .80);
        float3 mapped = normalize(N * sqrt(max(.03, 1 - dot(xy, xy))) + normalize(in.worldTangent) * xy.x
                                 + normalize(in.worldBitangent) * xy.y);
        N = normalize(mix(N, mapped, .68));
        roughness = clamp(packed.b, .27, .82);
    }
    float dielectricF0 = surface.surface == 5 ? 0.025 : 0.035;
    float3 F0 = mix(float3(dielectricF0), albedo, surface.metallic);
    float3 color = albedo * float3(.31,.33,.35);
    if (scenery.strength > 0) {
        // Open sky and the warmer road contribute separately in the shadow of an eave.
        float skyWeight = smoothstep(-.8,.84,N.y);
        color = albedo * mix(float3(.13,.114,.096),float3(.39,.46,.52),skyWeight);
        float3 ray = reflect(-V,N);
        float2 uv = float2(fract(atan2(ray.z,ray.x)*.15915494+.45),acos(clamp(ray.y,-1.0,1.0))*.31830989);
        constexpr sampler env(s_address::repeat,t_address::clamp_to_edge,filter::linear,mip_filter::linear);
        float3 reflection = daylightSky.sample(env,uv,level(roughness*6)).rgb;
        color += reflection * fresnelSchlick3D(saturate(dot(N,V)),F0) * (.68-.42*roughness);
    }
    if (surface.metallic > .5) {
        float sky = smoothstep(-.30, .42, reflect(-V, N).y);
        color += albedo * surface.metallic * mix(float3(.045,.045,.040), float3(.34,.38,.43), sky);
    }
    for (int i=0;i<lighting.activeLightCount && i<MAX_LIGHTS;i++) {
        Light light = lighting.lights[i];
        float3 L = normalize(light.type==0 ? light.position : light.position-in.worldPosition);
        float3 H = normalize(V+L);
        float nl = max(dot(N,L),0.0), nv = max(dot(N,V),.001);
        float3 F = fresnelSchlick3D(max(dot(H,V),0.0),F0);
        float D = distributionGGX3D(N,H,roughness);
        float G = geometrySmith3D(N,V,L,roughness);
        float3 specular = D*G*F/max(4*nl*nv,.001);
        if (surface.surface == 2) {
            // Light scatters in a band perpendicular to the actual comb direction.
            float3 strand = normalize(in.worldTangent);
            float across = dot(strand, H);
            float broad = exp(-((across+.16)*(across+.16)) / .089);
            float glint = exp(-((across-.12)*(across-.12)) / .024);
            specular = .11*specular + float3(.044,.033,.030)*broad
                    + float3(.031,.032,.035)*glint;
        } else if (surface.surface == 5) {
            float glint = smoothstep(.984, .998, dot(reflect(-V, N), L));
            float2 iris = 4 * (in.uv - .5);
            float2 reflection = .85 * float2(dot(H, normalize(in.worldTangent)), -dot(H, normalize(in.worldBitangent)));
            float2 spot = (iris - reflection) * float2(.85, 1.15);
            specular += .45 * glint + .62 * exp(-dot(spot,spot) * 90);
        }
        if (surface.surface == 1) {
            float grazing = pow(1-saturate(dot(N,V)),2.0);
            color += albedo*light.color*float3(.034,.012,.008)*grazing*saturate(.5+.5*dot(-N,L))*light.intensity;
        }
        float diffuse = surface.surface==1 ? max((dot(N,L)+.22)/1.22,0.0) : nl;
        float visibility = i == 0 && light.type == 0 && shadow.strength > 0.0
            ? computeShadowFactor(in.worldPosition, shadow, shadowMap) : 1.0;
        if (i == 0 && scenery.strength > 0) visibility *= computeShadowFactor(in.worldPosition + N*.018, scenery, terrainShadow);
        color += ((1-F)*(1-surface.metallic)*albedo*diffuse/PI_3D + specular*nl)
            *light.color*light.intensity*visibility;
    }
    // The world is rendered into an SDR target; keep the portrait's skin and
    // white silk inside that range while preserving moving geometric highlights.
    color += swordIncident(in.worldPosition,N,lamps) * (albedo*.72+float3(.055));
    color = color/(1+color*.35);
    return float4(pow(max(color,0.0),float3(1.0/2.2)),1);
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
    float3 base = colorTexture.sample(textureSampler, uv).rgb;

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
    float aoFactor = 1.0 - saturate(ao * u.strength);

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

fragment float4 fxaaFragmentShaderPP(
    PostProcessVertexOut3D in [[stage_in]],
    texture2d<float> inputTexture [[texture(0)]],
    sampler textureSampler [[sampler(0)]],
    constant FxaaUniformsPP& u [[buffer(0)]]
) {
    float2 uv = in.texCoord;

    // Sample neighborhood
    float3 rgbM  = inputTexture.sample(textureSampler, uv).rgb;
    float3 rgbNW = inputTexture.sample(textureSampler, uv + (-1.0) * u.invResolution).rgb;
    float3 rgbNE = inputTexture.sample(textureSampler, uv + float2( 1.0, -1.0) * u.invResolution).rgb;
    float3 rgbSW = inputTexture.sample(textureSampler, uv + float2(-1.0,  1.0) * u.invResolution).rgb;
    float3 rgbSE = inputTexture.sample(textureSampler, uv + ( 1.0) * u.invResolution).rgb;

    // Luma (Rec.709)
    float lumaM  = dot(rgbM,  float3(0.299, 0.587, 0.114));
    float lumaNW = dot(rgbNW, float3(0.299, 0.587, 0.114));
    float lumaNE = dot(rgbNE, float3(0.299, 0.587, 0.114));
    float lumaSW = dot(rgbSW, float3(0.299, 0.587, 0.114));
    float lumaSE = dot(rgbSE, float3(0.299, 0.587, 0.114));

    float lumaMin = min(lumaM, min(min(lumaNW, lumaNE), min(lumaSW, lumaSE)));
    float lumaMax = max(lumaM, max(max(lumaNW, lumaNE), max(lumaSW, lumaSE)));
    float lumaRange = lumaMax - lumaMin;

    // Early exit if not an edge
    if (lumaRange < max(u.edgeThresholdMin, lumaMax * u.edgeThreshold)) {
        return float4(rgbM, 1.0);
    }

    // Edge direction
    float2 dir;
    dir.x = -((lumaNW + lumaNE) - (lumaSW + lumaSE));
    dir.y =  ((lumaNW + lumaSW) - (lumaNE + lumaSE));

    float2 absDir = abs(dir);
    float dirReduce = max((lumaNW + lumaNE + lumaSW + lumaSE) * (0.25 * 0.5), 1e-6);
    float rcpDirMin = 1.0 / (min(absDir.x, absDir.y) + dirReduce);

    dir = clamp(dir * rcpDirMin, float2(-8.0), float2(8.0)) * u.invResolution;

    // Sample along edge
    float3 rgbA = 0.5 * (
        inputTexture.sample(textureSampler, uv + dir * (1.0/3.0 - 0.5)).rgb +
        inputTexture.sample(textureSampler, uv + dir * (2.0/3.0 - 0.5)).rgb
    );

    float3 rgbB = rgbA * 0.5 + 0.25 * (
        inputTexture.sample(textureSampler, uv + dir * (0.0/3.0 - 0.5)).rgb +
        inputTexture.sample(textureSampler, uv + dir * (3.0/3.0 - 0.5)).rgb
    );

    float lumaB = dot(rgbB, float3(0.299, 0.587, 0.114));
    float3 rgbResult = (lumaB < lumaMin || lumaB > lumaMax) ? rgbA : rgbB;

    // Subpixel aliasing removal (very lightweight)
    float lumaAvg = (lumaNW + lumaNE + lumaSW + lumaSE) * 0.25;
    float subpixFactor = saturate(abs(lumaAvg - lumaM) / max(lumaRange, 1e-6));
    subpixFactor = subpixFactor * subpixFactor * u.subpix;
    rgbResult = mix(rgbM, rgbResult, subpixFactor);

    return float4(rgbResult, 1.0);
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
struct SwordArtFrame { float4x4 viewProjection, model; float4 eyeAlpha, flow, viewport; };
struct SwordArtVarying {
    float4 position [[position]];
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
        for (int k=0;k<5;k++) {
            float z=(.8-.4*float(k))*interval;
            float3 p=sampleOrigin+view*z+v.normal.z*.21;
            float field=swordFbm(p*2.4);
            float boundary=saturate(1-dot(plane,plane)-z*z);
            float rho=smoothstep(.32,.75,field+.18*boundary)*sqrt(boundary);
            float scatter=(1-exp(-rho*interval*.83))*trans;
            radiance+=scatter*(.68+.54*field+.22*z);
            trans-=scatter;
        }
        s.opacity*=1-trans;
        s.color=base*(.65+.49*radiance/max(.001,1-trans));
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
            // Pearlescent hairs and traveling veins are fixed to the running stag's skinned surface.
            float3 p=v.detail.xyz;
            float grain=swordFbm(p*float3(6,9,3)+float3(0,0,-t*1.9));
            float phase=9*p.z+5*p.y+grain*5.5-t*3.1;
            float veins=pow(saturate(.5+.5*cos(phase)),13.0)*(.38+.62*grain);
            float pigment=saturate(dot(base,float3(.28,.58,.14))*1.5);
            s.color=base*(.56+.40*diffuse)+pigment*(float3(.40,.64,.68)*rim+.34*veins);
            s.opacity*=.76+.18*rim+.06*veins;
            s.emission=pigment*(float3(.67,.91,1)*(.72*rim+.42*veins));
        } else {
            float2 uv=v.detail.xy;
            float middle=uv.y*2-1;
            float lateral=abs(fract(uv.x*7.2-abs(middle)*.61+v.detail.z*.3)-.5);
            float main=swordLine(middle,.021,max(.018,fwidth(middle)));
            float small=(1-smoothstep(.008,.080,lateral))*smoothstep(.03,.33,abs(middle));
            float edge=pow(abs(middle),5.0);
            s.color=base*(.59+.46*diffuse+.12*small)+float3(.56,.66,.29)*(main*.54+edge*.21)+rim*.17;
            s.emission=base*(.08+.45*main+.25*edge);
        }
    } else if (kind < 3.5) {
        float u=v.detail.x, across=v.detail.y;
        float3 q=float3(u*5.7,v.detail.z,t*2.4);
        float curl=(swordNoise(q)-.5)*.19;
        float aa=clamp(fwidth(across)*.60,.025,.47);
        float core=swordLine(across-curl,.075,aa+.06);
        float wire=swordLine(abs(across-curl)-(.43+.10*sin(u*16+v.detail.z)),.025,aa+.024);
        float grain=swordNoise(float3(u*34-t*9,v.detail.z,2.1));
        float sheath=pow(saturate(1-abs(across)),1.65);
        float end=smoothstep(0,.07,u)*(1-smoothstep(.89,1.0,u));
        s.opacity*=end*saturate(.08*sheath+.84*core+.44*wire*(.38+.62*grain)+.45*sheath);
        s.color=mix(base,float3(.96,.99,1),core*.65)*(.88+.49*core);
        s.emission=mix(base,s.color,.30)*(core*1.9+.67*wire+.27*sheath);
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
        float foam=smoothstep(.60,.86,art.y*.54+chatter*.61+.09*ripple);
        float3 reflected=mix(float3(.13,.48,.50),float3(.51,.75,.78),saturate(n.y*.5+.5));
        s.color=mix(behind*float3(.60,.88,.88),reflected,fresnel)+float3(.68,.85,.83)*foam*(.43+.24*chatter);
        s.opacity*=saturate(.52+.31*fresnel+.42*foam);
        s.emission=float3(.54,.85,.80)*foam*foam*.69;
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
        s.color=ash+float3(1,.59,.19)*hot+float3(.38,.35,.53)*rim*.8;
        s.opacity*=.65+.30*smoothstep(.21,.71,turbulence);
        s.emission=float3(1,.50,.15)*hot*1.85+float3(.31,.28,.51)*rim*.36;
    }
    return s;
}

fragment float4 swordArtFragment(SwordArtVarying v [[stage_in]],constant SwordArtFrame& frame [[buffer(0)]],
                                 texture2d<float> background [[texture(0)]]) {
    SwordShade s=shadeSword(v,frame,background);
    return float4(s.color,s.opacity);
}
fragment float4 swordArtEmission(SwordArtVarying v [[stage_in]],constant SwordArtFrame& frame [[buffer(0)]],
                                 texture2d<float> background [[texture(0)]]) {
    // Black smoke and the non-emissive half of the refracted water make no contribution to bloom.
    if(v.normal.w < -.5) return float4(0);
    SwordShade s=shadeSword(v,frame,background);
    return float4(s.emission*s.opacity*frame.flow.w,0);
}
fragment float4 swordGlowComposite(PostProcessVertexOut3D in [[stage_in]],texture2d<float> mask [[texture(0)]],
        sampler linearSampler [[sampler(0)]],constant ContentRect& picture [[buffer(1)]]) {
    float3 energy=mask.sample(linearSampler,inPicture(pictureUV(in.texCoord,picture),picture)).rgb;
    return float4(.56*(1-exp(-energy*1.55)),0);
}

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
