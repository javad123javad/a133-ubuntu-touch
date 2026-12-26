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
 enum{W=256}; GLuint ct=tex(W,W,0),f,rb; GenFramebuffers(1,&f);BindFramebuffer(GL_FRAMEBUFFER,f);FramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,ct,0);
 GenRenderbuffers(1,&rb);BindRenderbuffer(GL_RENDERBUFFER,rb);RenderbufferStorage(GL_RENDERBUFFER,GL_DEPTH24_STENCIL8,W,W);FramebufferRenderbuffer(GL_FRAMEBUFFER,GL_DEPTH_STENCIL_ATTACHMENT,GL_RENDERBUFFER,rb);
 if(CheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE){puts("fbo");return 2;}
 Viewport(0,0,W,W);Enable(GL_DEPTH_TEST); static unsigned char up[64*64*4];memset(up,255,sizeof up);
 const char*name[]={"nothing between","small upload to used texture","large upload to used texture","copy from framebuffer","flush","new texture"}; int bad=0;
 GLuint big=tex(512,512,255); static unsigned char lg[512*512*4]; memset(lg,255,sizeof lg);
 for(int m=0;m<6;m++){int wrong=0; for(int k=0;k<20;k++){
  GLuint t=tex(64,64,255); BindTexture(GL_TEXTURE_2D,m==2?big:t);
  ClearColor(0,0,0,1);ClearDepthf(1);Clear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_STENCIL_BUFFER_BIT);
  DepthFunc(GL_LESS);Uniform1f(uz,0.0);Uniform1f(ub,0.2);DrawArrays(GL_TRIANGLES,0,3);        // near
  switch(m){case 1:TexSubImage2D(GL_TEXTURE_2D,0,0,0,24,24,GL_RGBA,GL_UNSIGNED_BYTE,up);break;case 2:TexSubImage2D(GL_TEXTURE_2D,0,0,0,512,512,GL_RGBA,GL_UNSIGNED_BYTE,lg);break;
   case 3:CopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,8,8);break;case 4:Flush();break;case 5:t=tex(100,100,255);break;}
  Uniform1f(uz,0.5);Uniform1f(ub,1.0);DrawArrays(GL_TRIANGLES,0,3);                          // behind: must stay hidden
  Uniform1f(uz,-0.5);Uniform1f(ub,0.6);DrawArrays(GL_TRIANGLES,0,3);                         // in front: must be seen
  GLenum a[]={GL_DEPTH_ATTACHMENT,GL_STENCIL_ATTACHMENT};InvalidateFramebuffer(GL_FRAMEBUFFER,2,a);Flush();
  unsigned char p[4];ReadPixels(200,200,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p); if(abs(p[2]-153)>3)wrong++;
  // same without the front one: the hidden one must not show
  Clear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT|GL_STENCIL_BUFFER_BIT);Uniform1f(uz,0.0);Uniform1f(ub,0.2);DrawArrays(GL_TRIANGLES,0,3);
  switch(m){case 1:TexSubImage2D(GL_TEXTURE_2D,0,0,0,24,24,GL_RGBA,GL_UNSIGNED_BYTE,up);break;case 2:TexSubImage2D(GL_TEXTURE_2D,0,0,0,512,512,GL_RGBA,GL_UNSIGNED_BYTE,lg);break;
   case 3:CopyTexSubImage2D(GL_TEXTURE_2D,0,0,0,0,0,8,8);break;case 4:Flush();break;case 5:t=tex(100,100,255);break;}
  Uniform1f(uz,0.5);Uniform1f(ub,1.0);DrawArrays(GL_TRIANGLES,0,3); InvalidateFramebuffer(GL_FRAMEBUFFER,2,a);Flush();
  ReadPixels(200,200,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p); if(abs(p[2]-51)>3)wrong++;
 } printf("%-30s wrong %d of 40, error %x\n",name[m],wrong,GetError()); bad+=wrong;} return bad>0;}
