#include "itemview.h"
#include "chr.h"
#include "skin_shbin.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PACK_DIR "sdmc:/3ds/sh23ds"

// The item screen's model (the PC's item menu turns the item's model in the middle of the screen):
// pack/events/itemmdl.txt gives each item's model (tools/sh2conv/stagemodels.py), drawn with the
// skinning shader under one soft light, the last one kept loaded.

static shaderProgram_s s_prog;
static DVLB_s* s_dvlb;
static int s_uProj, s_uModelView, s_uBones;
static C3D_LightEnv s_env;
static C3D_Light s_light;
static bool s_ready;
static Character s_chr;
static int s_item = -1;
static bool s_chr_ok;

static float lut_one(float x, float unused) { (void)x, (void)unused; return 1.0f; }

static const C3D_Material s_mat = {
	{ 0.8f, 0.8f, 0.8f },      // ambient
	{ 0.6f, 0.6f, 0.6f },      // diffuse
	{ 0.0f, 0.0f, 0.0f },
	{ 0.0f, 0.0f, 0.0f }, { 0.0f, 0.0f, 0.0f },
};
static C3D_LightLut s_d0;

static void init(void)
{
	s_ready = true;
	s_dvlb = DVLB_ParseFile((u32*)skin_shbin, skin_shbin_size);
	shaderProgramInit(&s_prog);
	shaderProgramSetVsh(&s_prog, &s_dvlb->DVLE[0]);
	s_uProj = shaderInstanceGetUniformLocation(s_prog.vertexShader, "projection");
	s_uModelView = shaderInstanceGetUniformLocation(s_prog.vertexShader, "modelView");
	s_uBones = shaderInstanceGetUniformLocation(s_prog.vertexShader, "bones");
	C3D_LightEnvInit(&s_env);
	C3D_LightEnvMaterial(&s_env, &s_mat);
	chr_light_ambient(&s_env, 1.0f, 1.0f, 1.0f);
	LightLut_FromFunc(&s_d0, lut_one, 0.0f, false);
	C3D_LightEnvLut(&s_env, GPU_LUT_D0, GPU_LUTINPUT_NH, false, &s_d0);
	C3D_LightInit(&s_light, &s_env);
	chr_light_color(&s_light, 1.0f, 1.0f, 1.0f, 0.6f);
	C3D_FVec dir = FVec4_New(-0.4f, 0.6f, 0.7f, 0.0f);     // view space, towards the light
	C3D_LightPosition(&s_light, &dir);
	// a parallel light set up in full, as chrlight.c's set_parallel (the console turned characters
	// black under lights whose spot and distance settings were left as they were; Azahar did not)
	C3D_LightSpotEnable(&s_light, false);
	C3D_LightDistAttnEnable(&s_light, false);
	C3D_LightEnable(&s_light, true);
}

// citro3d writes a light environment's registers only when something in it changed since it last
// wrote them, not when it is bound again; between two of these draws the room's character lights
// (chrlight.c) have written theirs, so the model would be lit by what they left (the console drew it
// right for one frame, then black). Setting the material and the table again marks it all to be
// written: the environment, its table and the light.
static void rewrite_lights(void)
{
	C3D_LightEnvMaterial(&s_env, &s_mat);
	chr_light_ambient(&s_env, 1.0f, 1.0f, 1.0f);
	C3D_LightEnvLut(&s_env, GPU_LUT_D0, GPU_LUTINPUT_NH, false, &s_d0);
}

static bool model_of(int item, char* folder, char* name)
{
	FILE* f = fopen(PACK_DIR "/events/itemmdl.txt", "r");
	if (!f)
		return false;
	char line[96];
	bool found = false;
	while (!found && fgets(line, sizeof line, f)) {
		int it;
		unsigned kind;
		if (sscanf(line, "%d %x %7s %23s", &it, &kind, folder, name) == 4 && it == item)
			found = true;
	}
	fclose(f);
	return found;
}

bool itemview_has(int item)
{
	if (item != s_item) {
		if (s_chr_ok)
			chr_free(&s_chr);
		s_chr_ok = false;
		s_item = item;
		char folder[8], name[24], dir[64], err[64];
		if (model_of(item, folder, name)) {
			snprintf(dir, sizeof dir, PACK_DIR "/chr/%s", folder);
			s_chr_ok = chr_load(&s_chr, dir, name, err, sizeof err);
		}
		if (s_chr_ok)
			chr_pose(&s_chr, NULL, 0.0f);
	}
	return s_chr_ok;
}

void itemview_free(void)
{
	if (s_chr_ok)
		chr_free(&s_chr);
	s_chr_ok = false;
	s_item = -1;
}

// Draws the model with proj, turned by angle, into whatever target and viewport are set.
static void draw_model(const C3D_Mtx* proj, float angle)
{
	// fit the model's bounds: its centre at the origin, far enough back for its size
	float c[3], r2 = 1.0f;
	for (int i = 0; i < 3; i++) {
		c[i] = (s_chr.bbox_min[i] + s_chr.bbox_max[i]) * 0.5f;
		float h = (s_chr.bbox_max[i] - s_chr.bbox_min[i]) * 0.5f;
		r2 += h * h;
	}
	float r = sqrtf(r2);                 // the bounding sphere, so any turn fits
	C3D_Mtx mv;
	Mtx_Identity(&mv);
	Mtx_Translate(&mv, 0.0f, 0.0f, -r * 4.0f, true);
	Mtx_RotateX(&mv, (float)M_PI + 0.35f, true);   // y points down in the game: turn it over, tilted
	Mtx_RotateY(&mv, angle, true);
	Mtx_Translate(&mv, -c[0], -c[1], -c[2], true);
	C3D_BindProgram(&s_prog);
	C3D_AttrInfo* ai = C3D_GetAttrInfo();
	AttrInfo_Init(ai);
	AttrInfo_AddLoader(ai, 0, GPU_FLOAT, 3);
	AttrInfo_AddLoader(ai, 1, GPU_FLOAT, 2);
	AttrInfo_AddLoader(ai, 2, GPU_UNSIGNED_BYTE, 4);
	AttrInfo_AddLoader(ai, 3, GPU_UNSIGNED_BYTE, 4);
	AttrInfo_AddLoader(ai, 4, GPU_BYTE, 4);
	C3D_FVUnifMtx4x4(GPU_VERTEX_SHADER, s_uProj, proj);
	C3D_FVUnifMtx4x4(GPU_VERTEX_SHADER, s_uModelView, &mv);
	C3D_DepthTest(true, GPU_GREATER, GPU_WRITE_ALL);
	C3D_DepthMap(true, -1.0f, 0.0f);
	C3D_AlphaBlend(GPU_BLEND_ADD, GPU_BLEND_ADD, GPU_ONE, GPU_ZERO, GPU_ONE, GPU_ZERO);
	// the model is drawn at the start of a frame, before the room: no fog or stencil may carry over
	// from the last frame's draws (the room's fog, black in most rooms, left on when the fog volumes,
	// the lens flare and the Soft picture are all off, would cover the model)
	C3D_FogGasMode(GPU_NO_FOG, GPU_PLAIN_DENSITY, false);
	C3D_StencilTest(false, GPU_ALWAYS, 0, 0, 0);
	rewrite_lights();
	C3D_LightEnvBind(&s_env);
	// the characters' textures are drawn twice as bright as they are stored (the PC's 0..0x80
	// colour range): a third stage doubles what chr_draw's first stage gives
	C3D_TexEnv* e2 = C3D_GetTexEnv(2);
	C3D_TexEnvInit(e2);
	C3D_TexEnvSrc(e2, C3D_Both, GPU_PREVIOUS, 0, 0);
	C3D_TexEnvFunc(e2, C3D_Both, GPU_REPLACE);
	C3D_TexEnvScale(e2, C3D_RGB, GPU_TEVSCALE_2);
	chr_draw(&s_chr, s_uBones);
	C3D_TexEnvInit(C3D_GetTexEnv(2));
	C3D_LightEnvBind(NULL);
	C3D_AlphaTest(false, GPU_ALWAYS, 0);
	C3D_DepthTest(false, GPU_ALWAYS, GPU_WRITE_COLOR);
}

void itemview_draw(int item, float x0, float y0, float x1, float y1, float angle)
{
	if (!itemview_has(item))
		return;
	if (!s_ready)
		init();
	// the bottom screen's target is 240 x 320 turned: screen x runs along the target's y
	int vx = 240 - (int)y1, vy = 320 - (int)x1, vw = (int)(y1 - y0), vh = (int)(x1 - x0);
	C3D_SetViewport(vx, vy, vw, vh);
	C3D_Mtx proj;
	Mtx_PerspTilt(&proj, C3D_AngleFromDegrees(30.0f), (x1 - x0) / (y1 - y0), 5.0f, 20000.0f, false);
	draw_model(&proj, angle);
	C3D_SetViewport(0, 0, 240, 320);
}

// The top screen's item (port/UI.md): the model drawn into a texture of its own, cleared to
// transparent, which the caller then puts over the dimmed room. The target is made once and kept
// (VRAM: 256 KB of colour, 128 KB of depth), so nothing the GPU may still read is freed.
#define RT_SIZE 256
static C3D_Tex s_rt_tex;
static C3D_RenderTarget* s_rt;

C3D_Tex* itemview_render(int item, float angle)
{
	if (!itemview_has(item))
		return NULL;
	if (!s_ready)
		init();
	if (!s_rt) {
		if (!C3D_TexInitVRAM(&s_rt_tex, RT_SIZE, RT_SIZE, GPU_RGBA8))
			return NULL;
		s_rt = C3D_RenderTargetCreateFromTex(&s_rt_tex, GPU_TEXFACE_2D, 0, GPU_RB_DEPTH16);
		if (!s_rt) {
			C3D_TexDelete(&s_rt_tex);
			return NULL;
		}
		C3D_TexSetFilter(&s_rt_tex, GPU_LINEAR, GPU_LINEAR);
	}
	C3D_RenderTargetClear(s_rt, C3D_CLEAR_ALL, 0, 0);
	C3D_FrameDrawOn(s_rt);
	C3D_Mtx proj;
	Mtx_Persp(&proj, C3D_AngleFromDegrees(30.0f), 1.0f, 5.0f, 20000.0f, false);
	draw_model(&proj, angle);
	return &s_rt_tex;
}
