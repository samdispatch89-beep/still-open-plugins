// Multiplane compositor + post effects. BGRA premultiplied uint8.
#include <stdint.h>
#include <math.h>
#include <string.h>
#include <stdlib.h>
#include <omp.h>

static inline float clampf(float v, float a, float b){ return v<a?a:(v>b?b:v); }

// inv: screen(x,y) -> src(u,v): u=i0*x+i1*y+i2, v=i3*x+i4*y+i5
// bbox in screen coords. mode 0=over, 1=add, 2=multiply(dst*=src color, alpha-weighted)
// gain: color multipliers; fog: mix toward fog color (premult by alpha)
void comp(uint8_t* dst, int W, int H,
          const uint8_t* src, int sw, int sh, int sstride,
          const uint8_t* src2, float t2,
          const float* inv, int x0, int y0, int x1, int y1,
          float opacity, float gb, float gg, float gr,
          float fog, float fb, float fg, float fr,
          int mode, int wrap)
{
    if (x0<0) x0=0; if (y0<0) y0=0; if (x1>W) x1=W; if (y1>H) y1=H;
    if (x0>=x1||y0>=y1||opacity<=0.001f) return;
    float m0=opacity*gb*(1-fog), m1=opacity*gg*(1-fog), m2=opacity*gr*(1-fog);
    float f0=opacity*fog*fb, f1=opacity*fog*fg, f2=opacity*fog*fr;
    #pragma omp parallel for schedule(dynamic,8)
    for (int y=y0;y<y1;y++){
        uint8_t* d = dst + ((size_t)y*W + x0)*4;
        float u = inv[0]*x0 + inv[1]*y + inv[2] - 0.5f;
        float v = inv[3]*x0 + inv[4]*y + inv[5] - 0.5f;
        for (int x=x0;x<x1;x++, d+=4, u+=inv[0], v+=inv[3]){
            float uu=u, vv=v;
            int iu, iv;
            if (wrap){
                uu = fmodf(uu, (float)sw); if (uu<0) uu+=sw;
                vv = fmodf(vv, (float)sh); if (vv<0) vv+=sh;
            } else {
                if (uu < -1.f || vv < -1.f || uu >= sw || vv >= sh) continue;
            }
            iu = (int)floorf(uu); iv=(int)floorf(vv);
            float fu = uu-iu, fv = vv-iv;
            int iu1=iu+1, iv1=iv+1;
            if (wrap){ if (iu1>=sw) iu1-=sw; if (iv1>=sh) iv1-=sh; }
            float w00=(1-fu)*(1-fv), w10=fu*(1-fv), w01=(1-fu)*fv, w11=fu*fv;
            float c[4]={0,0,0,0};
            #define TAP(S,X,Y,WT) if ((X)>=0&&(Y)>=0&&(X)<sw&&(Y)<sh){ const uint8_t* p=S+(size_t)(Y)*sstride+(size_t)(X)*4; c[0]+=WT*p[0];c[1]+=WT*p[1];c[2]+=WT*p[2];c[3]+=WT*p[3]; }
            if (src2 && t2>0.f){
                float a=1-t2, b=t2;
                TAP(src,iu,iv,w00*a) TAP(src,iu1,iv,w10*a) TAP(src,iu,iv1,w01*a) TAP(src,iu1,iv1,w11*a)
                TAP(src2,iu,iv,w00*b) TAP(src2,iu1,iv,w10*b) TAP(src2,iu,iv1,w01*b) TAP(src2,iu1,iv1,w11*b)
            } else {
                TAP(src,iu,iv,w00) TAP(src,iu1,iv,w10) TAP(src,iu,iv1,w01) TAP(src,iu1,iv1,w11)
            }
            if (c[3] < 0.5f && mode!=1) continue;
            float al = c[3]*opacity/255.f;
            float s0 = c[0]*m0 + c[3]*f0, s1 = c[1]*m1 + c[3]*f1, s2 = c[2]*m2 + c[3]*f2;
            if (mode==0){
                float ia = 1.f-al;
                d[0]=(uint8_t)clampf(s0 + d[0]*ia,0,255);
                d[1]=(uint8_t)clampf(s1 + d[1]*ia,0,255);
                d[2]=(uint8_t)clampf(s2 + d[2]*ia,0,255);
                d[3]=(uint8_t)clampf(c[3]*opacity + d[3]*ia,0,255);
            } else if (mode==1){
                d[0]=(uint8_t)clampf(s0 + d[0],0,255);
                d[1]=(uint8_t)clampf(s1 + d[1],0,255);
                d[2]=(uint8_t)clampf(s2 + d[2],0,255);
            } else {
                // multiply: lerp dst toward dst*src/255 by alpha
                float ia=1.f-al;
                float k0 = (c[3]>0? c[0]/c[3]:1.f)*gb, k1=(c[3]>0? c[1]/c[3]:1.f)*gg, k2=(c[3]>0? c[2]/c[3]:1.f)*gr;
                d[0]=(uint8_t)clampf(d[0]*(ia + al*k0),0,255);
                d[1]=(uint8_t)clampf(d[1]*(ia + al*k1),0,255);
                d[2]=(uint8_t)clampf(d[2]*(ia + al*k2),0,255);
            }
        }
    }
}

// radial blur (god rays) on small float-free uint8 BGR image (3ch, packed w*h*3)
void radial(const uint8_t* src, uint8_t* dst, int w, int h, float cx, float cy, int n, float decay, float len)
{
    #pragma omp parallel for schedule(dynamic,4)
    for (int y=0;y<h;y++){
        for (int x=0;x<w;x++){
            float dx=(cx-x)*len/n, dy=(cy-y)*len/n;
            float px=x, py=y, wsum=0, a0=0,a1=0,a2=0, wt=1;
            for (int i=0;i<n;i++){
                int ix=(int)px, iy=(int)py;
                if (ix>=0&&iy>=0&&ix<w&&iy<h){
                    const uint8_t* p=src+((size_t)iy*w+ix)*3;
                    a0+=p[0]*wt; a1+=p[1]*wt; a2+=p[2]*wt;
                }
                wsum+=wt; wt*=decay; px+=dx; py+=dy;
            }
            uint8_t* d=dst+((size_t)y*w+x)*3;
            d[0]=(uint8_t)clampf(a0/wsum*2.f,0,255); d[1]=(uint8_t)clampf(a1/wsum*2.f,0,255); d[2]=(uint8_t)clampf(a2/wsum*2.f,0,255);
        }
    }
}

// final grade. frame BGRA. add: optional BGR small image upsampled (bloom/rays) already full size BGR (W*H*3) or NULL
// lut: 3*256 (per channel curves, B,G,R order), vig: W*H float multipliers (uint8 0..255 scaled), grain: tile gw*gh int8
// split toning: shadows tint (sb,sg,sr) highlights tint (hb,hg,hr) amounts in [-1,1]*20
void grade(uint8_t* f, int W, int H, const uint8_t* add, float addk,
           const uint8_t* lut, const uint8_t* vig, const int8_t* grain, int gw, int gh, int gox, int goy, float gk,
           float sat, float sb, float sg, float sr, float hb, float hg, float hr, int bar)
{
    #pragma omp parallel for schedule(dynamic,8)
    for (int y=0;y<H;y++){
        uint8_t* p = f + (size_t)y*W*4;
        if (y<bar || y>=H-bar){ memset(p,0,(size_t)W*4); for(int x=0;x<W;x++) p[x*4+3]=255; continue; }
        const uint8_t* a = add? add + (size_t)y*W*3 : 0;
        const uint8_t* vg = vig + (size_t)y*W;
        const int8_t* gr = grain + (size_t)((y+goy)%gh)*gw;
        for (int x=0;x<W;x++, p+=4){
            float b=p[0], g=p[1], r=p[2];
            if (a){ b += a[x*3]*addk; g += a[x*3+1]*addk; r += a[x*3+2]*addk; }
            // soft clip highlights
            float L = 0.114f*b+0.587f*g+0.299f*r;
            b = L + (b-L)*sat; g = L + (g-L)*sat; r = L + (r-L)*sat;
            float lt = clampf(L/255.f,0,1);
            float sh = (1-lt)*(1-lt), hi = lt*lt;
            b += sb*sh + hb*hi; g += sg*sh + hg*hi; r += sr*sh + hr*hi;
            float vv = vg[x]/255.f;
            b*=vv; g*=vv; r*=vv;
            float n = gr[(x+gox)%gw]*gk*(0.35f + 0.65f*(1-fabsf(lt-0.45f)*1.4f));
            b+=n; g+=n; r+=n;
            int ib=(int)clampf(b,0,255), ig=(int)clampf(g,0,255), ir=(int)clampf(r,0,255);
            p[0]=lut[ib]; p[1]=lut[256+ig]; p[2]=lut[512+ir]; p[3]=255;
        }
    }
}

// heightmap relight: h (float W*H), albedo BGR uint8, out BGRA premult opaque. light dir (lx,ly,lz) + point light option
void relight(const float* h, const uint8_t* alb, uint8_t* out, int w, int h_, float strength,
             float lx, float ly, float lz, int point, float px, float py, float pz,
             float amb, float lb, float lg, float lr, float spec, float falloff)
{
    #pragma omp parallel for schedule(dynamic,8)
    for (int y=1;y<h_-1;y++){
        for (int x=1;x<w-1;x++){
            size_t i=(size_t)y*w+x;
            float dx=(h[i+1]-h[i-1])*strength, dy=(h[i+w]-h[i-w])*strength;
            float nx=-dx, ny=-dy, nz=1.f; float nl=1.f/sqrtf(nx*nx+ny*ny+nz*nz); nx*=nl;ny*=nl;nz*=nl;
            float Lx=lx,Ly=ly,Lz=lz, att=1.f;
            if (point){ Lx=px-x; Ly=py-y; Lz=pz-h[i]*strength*0.5f; float d=sqrtf(Lx*Lx+Ly*Ly+Lz*Lz); Lx/=d;Ly/=d;Lz/=d; att = 1.f/(1.f+ (d*d)*falloff); }
            float nd = nx*Lx+ny*Ly+nz*Lz; if (nd<0) nd=0;
            float hz = Lz+1.f; float hl=sqrtf(Lx*Lx+Ly*Ly+hz*hz); float sp = (nx*Lx+ny*Ly+nz*hz)/hl; sp = sp>0? powf(sp,24.f)*spec:0;
            float k = amb + nd*att;
            const uint8_t* a=alb+i*3; uint8_t* o=out+i*4;
            o[0]=(uint8_t)clampf(a[0]*k*lb + sp*att*255*lb,0,255);
            o[1]=(uint8_t)clampf(a[1]*k*lg + sp*att*255*lg,0,255);
            o[2]=(uint8_t)clampf(a[2]*k*lr + sp*att*255*lr,0,255);
            o[3]=255;
        }
    }
}

// blend pre-warped premultiplied src (rw x rh) into dst at (ox,oy). src2 optional lerp.
void blend(uint8_t* dst, int W, int H, const uint8_t* src, const uint8_t* src2, float t2, int ox, int oy, int rw, int rh,
           float opacity, float gb, float gg, float gr, float fog, float fb, float fg, float fr, int mode)
{
    int ob = (int)(opacity*256.f+0.5f);
    float m0=opacity*gb*(1-fog), m1=opacity*gg*(1-fog), m2=opacity*gr*(1-fog);
    float f0=opacity*fog*fb, f1=opacity*fog*fg, f2=opacity*fog*fr;
    int simple = (src2==0 || t2<=0.f) && fog==0.f && gb==1.f && gg==1.f && gr==1.f;
    #pragma omp parallel for schedule(static)
    for (int y=0;y<rh;y++){
        int Y=y+oy; if (Y<0||Y>=H) continue;
        const uint8_t* s=src+(size_t)y*rw*4; const uint8_t* s2 = src2? src2+(size_t)y*rw*4:0;
        uint8_t* d=dst+((size_t)Y*W+ox)*4;
        for (int x=0;x<rw;x++, s+=4, d+=4){
            int X=x+ox; if (X<0||X>=W) { if (s2) s2+=4; continue; }
            float c0=s[0],c1=s[1],c2=s[2],c3=s[3];
            if (s2){ float a=1-t2; c0=c0*a+s2[0]*t2; c1=c1*a+s2[1]*t2; c2=c2*a+s2[2]*t2; c3=c3*a+s2[3]*t2; s2+=4; }
            if (c3<0.5f && mode!=1) continue;
            if (mode==0){
                if (simple){
                    int a = ((int)c3*ob)>>8, ia=255-a;
                    d[0]=(uint8_t)(( (int)c0*ob>>8) + (d[0]*ia+127)/255 > 255 ? 255 : ((int)c0*ob>>8) + (d[0]*ia+127)/255);
                    d[1]=(uint8_t)(( (int)c1*ob>>8) + (d[1]*ia+127)/255 > 255 ? 255 : ((int)c1*ob>>8) + (d[1]*ia+127)/255);
                    d[2]=(uint8_t)(( (int)c2*ob>>8) + (d[2]*ia+127)/255 > 255 ? 255 : ((int)c2*ob>>8) + (d[2]*ia+127)/255);
                    continue;
                }
                float al=c3*opacity/255.f, ia=1.f-al;
                d[0]=(uint8_t)clampf(c0*m0+c3*f0 + d[0]*ia,0,255);
                d[1]=(uint8_t)clampf(c1*m1+c3*f1 + d[1]*ia,0,255);
                d[2]=(uint8_t)clampf(c2*m2+c3*f2 + d[2]*ia,0,255);
            } else if (mode==1){
                d[0]=(uint8_t)clampf(c0*m0+c3*f0 + d[0],0,255);
                d[1]=(uint8_t)clampf(c1*m1+c3*f1 + d[1],0,255);
                d[2]=(uint8_t)clampf(c2*m2+c3*f2 + d[2],0,255);
            } else {
                float al=c3*opacity/255.f, ia=1.f-al;
                float k0=c0/c3*gb, k1=c1/c3*gg, k2=c2/c3*gr;
                d[0]=(uint8_t)clampf(d[0]*(ia+al*k0),0,255);
                d[1]=(uint8_t)clampf(d[1]*(ia+al*k1),0,255);
                d[2]=(uint8_t)clampf(d[2]*(ia+al*k2),0,255);
            }
        }
    }
}
