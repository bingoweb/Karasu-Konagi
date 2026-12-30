// The glare round the flame that hangs in the last grave: what the eye itself makes of so bright a point in the dark, with the vapour that rises off warm glass over cold water.
import { AddEquation, CustomBlending, Mesh, NodeMaterial, OneFactor, PlaneGeometry, ZeroFactor, type Camera, type Vector3 } from 'three/webgpu';
import { ayar } from '../goruntu/deneme.ts';
import { Fn, exp, attribute, length, varying, vec4 } from '../goruntu/tsl.ts';

const EN = 0.9, HALE = ayar('hale', 4);  // metres across; how bright its heart is against the flame's strength
export function haleKur(fener: { guc: any; renk: any; yer: { value: Vector3 } }) {
  const m = new NodeMaterial(); m.fog = false; m.lights = false; m.transparent = true; m.depthWrite = false;
  m.blending = CustomBlending; m.blendEquation = AddEquation; m.blendSrc = OneFactor; m.blendDst = OneFactor; m.blendSrcAlpha = ZeroFactor; m.blendDstAlpha = OneFactor;  // the fourth place holds how far one sees: it stays
  m.fragmentNode = Fn(() => { const r = length(varying(attribute('position', 'vec3') as any).xy).toVar(); return vec4(fener.renk.mul(fener.guc).mul(HALE).mul(exp(r.div(-0.011)).add(exp(r.div(-0.075)).mul(0.055)).sub(0.0004).max(0)), 0); })();
  const levha = new Mesh(new PlaneGeometry(EN, EN), m); levha.name = 'hale'; levha.frustumCulled = false; levha.renderOrder = 9;
  /** It turns to whoever looks, a little before the glass. */
  const bak = (kamera: Camera): void => { levha.quaternion.setFromRotationMatrix(kamera.matrixWorld); levha.position.setFromMatrixPosition(kamera.matrixWorld).sub(fener.yer.value).setLength(0.09).add(fener.yer.value); levha.visible = (fener.guc.value as number) > 0; };
  return { levha, bak };
}
