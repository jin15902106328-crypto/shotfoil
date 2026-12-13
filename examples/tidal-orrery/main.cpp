// Tidal Orrery | A six-second orbital study for Shotfoil.
// Software rasterization only. The output is an RGB24 frame sequence, not text.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <vector>

namespace {
constexpr float MOON_RADIUS = 0.185f;
constexpr float TAU = 6.28318530718f;
constexpr int LOOP = 144;
constexpr float SKYLINE = 0.705f;

float sq(float x) { return x*x; }
float clamp(float x) { return std::min(1.f, std::max(0.f,x)); }
float hash(std::uint32_t s) {
    s ^= s >> 16; s *= 0x7feb352dU;
    s ^= s >> 15; s *= 0x846ca68bU;
    s ^= s >> 16; return (s & 65535) / 65535.f;
}
struct Color {
    float r=0,g=0,b=0;
    Color operator*(float n) const {return {r*n,g*n,b*n};}
    Color operator+(Color c) const {return {r+c.r,g+c.g,b+c.b};}
    void operator+=(Color c) { r+=c.r; g+=c.g; b+=c.b; }
};
constexpr Color sun{1.0f,.39f,.098f}, ice{.12f,.55f,.82f};
Color mix(Color a,Color b,float f) { return a*(1-f) + b*f; }
float noise(float x,float y) {
    int i=int(std::floor(x)),j=int(std::floor(y));
    std::uint32_t n=std::uint32_t(i)+std::uint32_t(j)*1637U;
    float a=x-i,b=y-j; a*=a*(3-2*a); b*=b*(3-2*b);
    return (hash(n)*(1-a)+hash(n+1)*a)*(1-b)+(hash(n+1637)*(1-a)+hash(n+1638)*a)*b;
}

// A camera looking almost edge-on through an inclined system of orbiting ribbons.
class Plate {
    const int w,h,sea;
    const float phase, cx, cy;
    std::vector<Color> sky;
    std::vector<unsigned char> pixels;
    void point(float x,float y,float size,Color c) {
        const float radius=std::max(1.f,size*h), k=1.f/sq(radius);
        const int x0=std::max(0,int(x-radius)), x1=std::min(w-1,int(x+radius));
        const int y0=std::max(0,int(y-radius)), y1=std::min(sea-1,int(y+radius));
        for(int j=y0;j<=y1;++j) for(int i=x0;i<=x1;++i) {
            float d=(sq(i-x)+sq(j-y))*k;
            if(d<1) sky[j*w+i]+=c*sq(1-d);
        }
    }
    void night() {
        for(int j=0;j<sea;++j) for(int i=0;i<w;++i) {
            float x=(i-cx)/h, y=(j-cy)/h, r=std::hypot(x,y), q=(sea-j)/float(h);
            float fog=noise(x*4+std::sin(phase)*.035f,y*6)+.48f*noise(x*8+38,y*19);
            Color c=Color{.002f,.006f,.016f} + ice*(.048f*std::exp(-r*2)*fog);
            c+=ice*((.018f+.10f*fog)*std::exp(-q*8));
            c+=sun*(.65f*std::exp(-q*17-std::abs(x-.19f)*4));
            c+=sun*((.20f+.18f*fog)*std::exp(-std::abs(r-MOON_RADIUS)*13)*
                   clamp(.6f+1.9f*x-1.6f*y));
            sky[j*w+i]=c;
        }
        for(int n=0;n<1650;++n) {
            const float v=hash(7*n+2);
            point(hash(7*n+4)*w,hash(7*n+5)*sea,.0008f+.0017f*sq(v),
                  mix(ice,sun,hash(n))*(sq(v)*(.33f+.16f*std::cos(phase+n))));
        }
    }
    void moon() {
        for(int j=0;j<sea;++j) for(int i=0;i<w;++i) {
            float x=(i-cx)/h, y=(j-cy)/h, r=std::hypot(x,y), d=r-MOON_RADIUS;
            auto& c=sky[j*w+i];
            if(d>.10f) continue;
            float angle=std::atan2(y,x), corona=clamp(.8f+.6f*std::cos(angle+.8f+.25f*std::sin(phase)));
            float sunspot=std::exp(-sq((angle+.84f+.36f*std::sin(phase))/.29f));
            Color light=mix(ice,sun,corona);
            float granite=noise(7*x,7*y)+.4f*noise(x*39,y*39);
            if(d<0) {
                float z=std::sqrt(std::max(0.f,1-sq(r/MOON_RADIUS)));
                c=Color{.002f,.005f,.012f} + ice*((.012f+.03f*granite)*sq(1-z));
                c+=light*(std::pow(1-z,5.f)*(.17f+.85f*sunspot));
            }
            c+=light*((.38f+2*corona+6*sunspot)*std::exp(-std::abs(d)*500.f));
            c+=light*((.04f+.55f*sunspot)*std::exp(-std::abs(d)*65.f));
        }
    }
    void ring(int band) {
        // Each dust mote occupies a stable 3D orbit. Its depth determines
        // occultation against the moon and differential focus at the lens.
        const bool copper=band==0;
        float tilt=copper?-.315f+.028f*std::sin(phase):.43f+.044f*std::cos(phase);
        float aperture=copper?.235f+.045f*std::sin(phase):.34f+.05f*std::cos(phase);
        float st=std::sin(tilt),ct=std::cos(tilt);
        int count=copper?102000:36000;
        for(int k=0;k<count;++k) {
            std::uint32_t n=9*(k+band*73000);
            float a=TAU*hash(n+1)+phase*(copper?1.f:-1.f);
            float lane=hash(n+2), grit=hash(n+3)-.5f;
            float radius=(copper?.29f:.255f)+(copper?.42f:.25f)*sq(lane);
            if(k%5==0) radius=(copper?.406f:.43f)+grit*.002f;
            if(k%13==0) radius=(copper?.555f:.31f)+grit*.001f;
            if(k%17==0) radius=(copper?.721f:.53f)+grit*.0005f;
            float z=radius*std::sin(a);
            float thick=.0025f+.013f*sq(lane);
            float x=radius*std::cos(a), y=z*aperture+thick*grit;
            float lens=1.f/(1.f-.25f*z);
            float px=(x*ct-st*y)*lens, py=(x*st+y*ct)*lens;
            if(z<0 && sq(px)+sq(py)<sq(MOON_RADIUS)) continue;
            Color hue=copper?mix(sun,Color{1,.76f,.43f},hash(n+4)*.46f):
                                mix(ice,Color{.6f,.85f,1.f},hash(n+4)*.32f);
            float grain=hash(n+6), ray=std::cos(14*radius-2*a+2*phase);
            float energy=(.035f+.17f*grain)*(.87f+.58f*ray)*(copper?1.f:.8f);
            if(k%5==0 || k%13==0) energy*=1.6f;
            if(k%43==0) energy*=6.8f;
            const float u=cx+px*h,v=cy+py*h;
            point(u,v,(.0016f+sq(grain)*.0022f)*lens,hue*energy);
            if(k%9==0) point(u,v,.016f*lens,hue*(energy*.16f));
        }
        for(int n=0;n<4;++n) {
            float a=TAU*n/4+phase*(copper?1.f:-1.f)+.65f;
            float r=(copper?.555f:.43f), z=r*std::sin(a), x=r*std::cos(a),y=z*aperture;
            float u=(x*ct-y*st)/(1-.25f*z),v=(x*st+y*ct)/(1-.25f*z);
            if(z<0 && sq(u)+sq(v)<sq(MOON_RADIUS)) continue;
            Color hue=copper?sun:ice;
            float sx=cx+u*h,sy=cy+v*h;
            point(sx,sy,.043f,hue*.15f);
            point(sx,sy,.014f,hue*1.7f);
            point(sx,sy,.005f,Color{7,6,4});
        }
    }
    void horizon() {
        for(int i=0;i<w;++i) {
            float x=(i-cx)/h;
            for(int layer=0;layer<3;++layer) {
                float u=4*x+layer*11;
                float ridge=(.008f+.09f*clamp(std::abs(x)*1.45f))*
                    (.28f+noise(u,18)+.45f*noise(u*6,19)+.15f*noise(u*23,20))*(1-layer*.27f);
                for(int j=std::max(0,sea-int(h*ridge));j<sea;++j) {
                    float mist=std::exp(-std::abs(x-.18f)*4);
                    sky[j*w+i]=mix(ice,sun,mist)*((.03f+.21f*mist)/(1.f+layer*2.5f));
                }
            }
        }
    }
    Color water(int i,int j) const {
        float depth=(j-sea)/float(h), x=(i-cx)/h;
        float t=4.f/(depth+.09f);
        float a=noise(x*16,t+std::sin(phase)+.37f*std::cos(phase+4*x));
        float b=noise(x*43+.4f*std::cos(phase),3*t+std::sin(phase+3));
        float ripple=(a-.5f)+.56f*(b-.5f);
        int yy=std::clamp(sea-1-int(h*depth*(1.2f+ripple*1.85f)),0,sea-1);
        int xx=std::clamp(i+int(ripple*depth*h*.27f),0,w-1);
        Color c=sky[yy*w+xx]*(.14f+.44f*sq(a)+.37f*b);
        float wake=std::exp(-std::abs(x-.16f)*10)*sq(a)*sq(b);
        return c+sun*wake+ice*((.025f+.02f*ripple)*(1-depth*2.6f));
    }
public:
    Plate(int width,int height,int frame): w(width),h(height),sea(int(h*SKYLINE)),
        phase(TAU*(frame%LOOP)/LOOP),cx(w*.5f+h*.025f*std::sin(phase)),
        cy(h*(.35f+.009f*std::cos(phase))),sky(w*sea),pixels(3*w*h){}
    bool write() {
        night(); moon(); ring(1); ring(0); horizon();
        for(int j=0;j<h;++j) for(int i=0;i<w;++i) {
            int idx=j*w+i;
            Color c=j<sea?sky[idx]:water(i,j);
            float vignette=1.02f-.73f*(sq(i/float(w)-.5f)+sq(j/float(h)-.5f));
            float dither=(hash(idx)-.5f)*3;
            auto grade=[=](float v){
                float t=v*vignette;
                return static_cast<unsigned char>(std::clamp(255*std::sqrt(t/(1+t))+dither,0.f,255.f));
            };
            pixels[3*idx]=grade(c.r); pixels[3*idx+1]=grade(c.g); pixels[3*idx+2]=grade(c.b);
        }
        return std::fwrite(pixels.data(),1,pixels.size(),stdout)==pixels.size();
    }
};
}

int main(int argc,char** argv) {
    if(argc!=6) return 2;
    const int w=std::atoi(argv[2]),h=std::atoi(argv[3]);
    const int start=std::atoi(argv[4]),count=std::atoi(argv[5]);
    if(w<64||h<36||w>4096||h>2304||start<0||start>143||count<1||count>144-start) return 2;
    for(int f=start;f<start+count;++f) if(!Plate(w,h,f).write()) return 1;
    return 0;
}
