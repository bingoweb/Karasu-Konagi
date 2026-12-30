// three's shader language without its types: they know only a part of what its nodes can do, and a shader is judged by the picture it draws.
import * as dil from 'three/tsl';

export const {
  Break, Discard, Fn, If, Loop, abs, acos, asin, atan, attribute, cameraPosition, ceil, clamp, cos, cross, dFdx, dFdy, dot, exp, exp2, float, floor,
  fract, instanceIndex, int, interleavedGradientNoise, inverseSqrt, ivec2, length, log, log2, max, min, mix, mod, normalize, outputStruct,
  positionWorld, pow, property, reflect, screenCoordinate, screenUV, select, sign, sin, smoothstep, sqrt, step, storage, tan, texture, texture3D,
  textureStore, uint, uniform, uniformArray, uvec3, varying, varyingProperty, vec2, vec3, vec4, vertexIndex,
} = dil as unknown as Record<string, any>;
