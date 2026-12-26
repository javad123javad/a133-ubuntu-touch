// Depth must survive a texture upload/copy in the middle of a frame although depth is invalidated at its end.
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define E(r,n,...) static r (*n)(__VA_ARGS__)
E(EGLDisplay,GPD,EGLenum,void*,const EGLint*); E(EGLBoolean,Init,EGLDisplay,EGLint*,EGLint*); E(EGLBoolean,CC,EGLDisplay,const EGLint*,EGLConfig*,EGLint,EGLint*);
E(EGLContext,Ctx,EGLDisplay,EGLConfig,EGLContext,const EGLint*); E(EGLBoolean,MC,EGLDisplay,EGLSurface,EGLSurface,EGLContext); E(EGLBoolean,BA,EGLenum);
#define GLF(X) X(GenTextures)X(BindTexture)X(TexImage2D)X(TexSubImage2D)X(TexParameteri)X(GenFramebuffers)X(BindFramebuffer)X(FramebufferTexture2D)X(GenRenderbuffers)X(BindRenderbuffer)X(RenderbufferStorage)X(FramebufferRenderbuffer)X(CreateShader)X(ShaderSource)X(CompileShader)X(CreateProgram)X(AttachShader)X(LinkProgram)X(UseProgram)X(GetUniformLocation)X(Uniform1f)X(Enable)X(DepthFunc)X(Clear)X(ClearColor)X(ClearDepthf)X(DrawArrays)X(InvalidateFramebuffer)X(Flush)X(Finish)X(ReadPixels)X(GetString)X(GetError)X(Viewport)X(CopyTexSubImage2D)X(CheckFramebufferStatus)X(GetProgramiv)X(DepthMask)X(TexStorage2D)
#define X(n) static __typeof__(gl##n) *n;
GLF(X)
#undef X
static const char *V="#version 300 es\nuniform float z;out vec2 t;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);t=p;gl_Position=vec4(p*2.-1.,z,1);}";
static const char *F="#version 300 es\nprecision mediump float;in vec2 t;uniform sampler2D s;uniform float b;out vec4 c;void main(){c=vec4(texture(s,t).rg,b,1);}";
static GLuint tex(int w,int h,int v){GLuint t;GenTextures(1,&t);BindTexture(GL_TEXTURE_2D,t);unsigned char*p=malloc(w*h*4);memset(p,v,w*h*4);TexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,w,h,0,GL_RGBA,GL_UNSIGNED_BYTE,p);free(p);TexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);TexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);return t;}
int main(void){
 void*l=dlopen("libEGL.so.1",RTLD_NOW); void*(*gpa)(const char*)=dlsym(l,"eglGetProcAddress");
 GPD=gpa("eglGetPlatformDisplay");Init=gpa("eglInitialize");CC=gpa("eglChooseConfig");Ctx=gpa("eglCreateContext");MC=gpa("eglMakeCurrent");BA=gpa("eglBindAPI");
#define X(n) n=gpa("gl" #n);
GLF(X)
 EGLDisplay d=GPD(EGL_PLATFORM_SURFACELESS_MESA,0,0); if(!Init(d,0,0)){puts("no egl");return 2;}
 BA(EGL_OPENGL_ES_API); EGLConfig c=0;EGLint n; EGLint ca[]={EGL_RENDERABLE_TYPE,EGL_OPENGL_ES3_BIT,EGL_SURFACE_TYPE,0,EGL_NONE};CC(d,ca,&c,1,&n);
 EGLint xa[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE}; EGLContext x=Ctx(d,n?c:0,0,xa); if(!MC(d,0,0,x)){puts("no ctx");return 2;}
 printf("%s\n",(char*)GetString(GL_RENDERER));
 GLuint pr=CreateProgram();for(int i=0;i<2;i++){GLuint s=CreateShader(i?GL_FRAGMENT_SHADER:GL_VERTEX_SHADER);ShaderSource(s,1,i?&F:&V,0);CompileShader(s);AttachShader(pr,s);}LinkProgram(pr);UseProgram(pr);
 GLint uz=GetUniformLocation(pr,"z"),ub=GetUniformLocation(pr,"b");

 void(*FT2M)(GLenum,GLenum,GLenum,GLuint,GLint,GLsizei)=gpa("glFramebufferTexture2DMultisampleEXT"); void(*Sc)(int,int,int,int)=gpa("glScissor"); void(*Dis)(GLenum)=gpa("glDisable"); void(*Del)(GLsizei,const GLuint*)=gpa("glDeleteTextures");
 const char*ex=(const char*)GetString(GL_EXTENSIONS); printf("msrtt %d\n",!!strstr(ex,"GL_EXT_multisampled_render_to_texture"));
 enum{W=256}; GLuint t=tex(W,W,64),s1=tex(8,8,255),f; GenFramebuffers(1,&f);BindFramebuffer(GL_FRAMEBUFFER,f);
 FT2M(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,t,0,4); printf("fbo %x\n",CheckFramebufferStatus(GL_FRAMEBUFFER));
 Viewport(0,0,W,W); static unsigned char up[32*32*4]; memset(up,200,sizeof up); int bad=0; unsigned char p[4],q[4],r[4];
 for(int k=0;k<10;k++){
  BindTexture(GL_TEXTURE_2D,s1);Enable(GL_SCISSOR_TEST);Sc(0,0,W,W/2);Uniform1f(uz,0);Uniform1f(ub,.2);DrawArrays(GL_TRIANGLES,0,3);Dis(GL_SCISSOR_TEST);Flush();
  BindTexture(GL_TEXTURE_2D,t);TexSubImage2D(GL_TEXTURE_2D,0,100,200,32,32,GL_RGBA,GL_UNSIGNED_BYTE,up);BindTexture(GL_TEXTURE_2D,s1);
  Enable(GL_SCISSOR_TEST);Sc(10,10,20,20);ClearColor(0,1,0,1);Clear(GL_COLOR_BUFFER_BIT);
  Sc(50,50,20,20);DrawArrays(GL_TRIANGLES,0,3);Dis(GL_SCISSOR_TEST);Finish();
  ReadPixels(15,15,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);ReadPixels(110,210,1,1,GL_RGBA,GL_UNSIGNED_BYTE,q);ReadPixels(200,240,1,1,GL_RGBA,GL_UNSIGNED_BYTE,r);
  if(p[0]>9||p[1]<250||abs(q[0]-200)>3||abs(r[0]-64)>3){bad++; if(bad==1)printf("first wrong: clear %d,%d upload %d rest %d\n",p[0],p[1],q[0],r[0]);}
 } printf("wrong %d of 10, error %x\n",bad,GetError()); return bad>0;}
