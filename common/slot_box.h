/* A game's retail box as a rotating 3D object. Art comes from
   tools/make_box_art.py: SYSTEM/SLOT/BOXES/<system>/<game>.box
     bytes 0..15  "SBX1", width, height, depth (texels), faces mask, 8 zero
     then, for each face in the mask (front, right side, back, left side):
     112 colours (BGR555), then width x height texels (depth x height for a
     side), stored column by column. Texels of the front and back are already
     16..127 and of the sides 128..239, because a box never shows two faces of
     the same pair at once: each pair has its own palette, and lighting a face
     is just dimming its palette. */
#define BOX_COLOURS 112
#define BOX_MAX_WIDTH 192
#define BOX_MAX_HEIGHT 192
#define BOX_MAX_DEPTH 64
#define BOX_ROWS 144        /* rows the box is drawn in; the name sits below */
#define BOX_CENTRE 72
#define BOX_ZOOM_MIN 256    /* Q8: the whole box on screen */
#define BOX_ZOOM_MAX 640
#define BOX_TURN 512        /* one full rotation */
enum { BOX_BACKGROUND, BOX_INK, BOX_FIRST_EVEN=16, BOX_FIRST_ODD=128 };
typedef struct {
    int width,height,depth;
    const unsigned char *face[4];   /* 0: this face has no scan */
    const uint16_t *palette[4];
    unsigned borrowed;              /* faces showing the other spine, greyed */
} SlotBox;
/* One screen column: texel pointer (or 0 with a flat index), rows and step. */
typedef struct {
    const unsigned char *texels;
    int top,bottom,v,step,flat;
} BoxColumn;

static const int16_t box_sine[129]={0,201,402,603,804,1005,1205,1406,1606,1806,2006,2205,2404,2603,2801,2999,3196,3393,3590,3786,3981,4176,4370,4563,4756,4948,5139,5330,5520,5708,5897,6084,6270,6455,6639,6823,7005,7186,7366,7545,7723,7900,8076,8250,8423,8595,8765,8935,9102,9269,9434,9598,9760,9921,10080,10238,10394,10549,10702,10853,11003,11151,11297,11442,11585,11727,11866,12004,12140,12274,12406,12537,12665,12792,12916,13039,13160,13279,13395,13510,13623,13733,13842,13949,14053,14155,14256,14354,14449,14543,14635,14724,14811,14896,14978,15059,15137,15213,15286,15357,15426,15493,15557,15619,15679,15736,15791,15843,15893,15941,15986,16029,16069,16107,16143,16176,16207,16235,16261,16284,16305,16324,16340,16353,16364,16373,16379,16383,16384};
static int Box_Sin(int angle)
{
    int a=angle&(BOX_TURN-1),sign=1;
    if(a>=256){a-=256;sign=-1;}
    return sign*box_sine[a>128?256-a:a];
}
static int Box_Cos(int angle){return Box_Sin(angle+128);}

/* Reads and checks a .box file image. */
static unsigned Box_Parse(SlotBox *box,const unsigned char *data,unsigned size)
{
    unsigned i,at=16;
    if(size<16 || memcmp(data,"SBX1",4)) return 0;
    box->width=data[4]; box->height=data[5]; box->depth=data[6];
    if(box->width<8 || box->width>BOX_MAX_WIDTH || box->height<8 ||
       box->height>BOX_MAX_HEIGHT || !box->depth || box->depth>BOX_MAX_DEPTH) return 0;
    for(i=0;i<4;i++) {
        unsigned across=i&1?box->depth:box->width,bytes=across*box->height;
        unsigned padded=(bytes+1)&~1u; /* keeps the next palette aligned */
        box->face[i]=0; box->palette[i]=0;
        if(!(data[7]&(1<<i))) continue;
        if(at+BOX_COLOURS*2+padded>size) return 0;
        box->palette[i]=(const uint16_t*)(data+at); at+=BOX_COLOURS*2;
        box->face[i]=data+at; at+=padded;
    }
    /* The database has one spine. It does for both sides, the copy greyed so
       it is not mistaken for a scan of that side. */
    box->borrowed=0;
    for(i=1;i<4;i+=2) {
        unsigned other=i^2;
        if(box->face[i] || !box->face[other]) continue;
        box->face[i]=box->face[other]; box->palette[i]=box->palette[other];
        box->borrowed|=1<<i;
    }
    return 1;
}
static uint16_t Box_Dim(uint16_t colour,int light)
{
    int r=(colour&31)*light>>8,g=(colour>>5&31)*light>>8,b=(colour>>10&31)*light>>8;
    return r|g<<5|b<<10;
}
/* Part of the way to grey: two parts colour, one its own shade, one mid grey. */
static uint16_t Box_Grey(uint16_t colour)
{
    int r=colour&31,g=colour>>5&31,b=colour>>10&31;
    int shade=(r+2*g+b)/4+14;
    r=(2*r+shade)/4; g=(2*g+shade)/4; b=(2*b+shade)/4;
    return r|g<<5|b<<10;
}
/* The palette for one viewing angle: only the visible faces' halves matter. */
static void Box_Palette(const SlotBox *box,int angle,const int *visible,uint16_t *palette)
{
    int f,i;
    palette[BOX_BACKGROUND]=3|3<<5|4<<10;
    palette[BOX_INK]=0x7fff;
    for(f=0;f<4;f++) {
        int facing,light,first=f&1?BOX_FIRST_ODD:BOX_FIRST_EVEN;
        if(!visible[f]) continue;
        facing=f&1?Box_Sin(angle):Box_Cos(angle);
        if(facing<0) facing=-facing;
        light=112+(144*facing>>14);
        for(i=0;i<BOX_COLOURS;i++) {
            uint16_t colour=box->face[f]?box->palette[f][i]:(uint16_t)(12|12<<5|13<<10);
            if(box->borrowed&(1<<f)) colour=Box_Grey(colour);
            palette[first+i]=Box_Dim(colour,light);
        }
    }
}
/* Projects the four upright edges and fills in what each screen column shows.
   visible[f] is set for the faces that face the camera. */
/* zoom is Q8; pan_x and pan_y slide the picture, in screen pixels. */
static void Box_Project(const SlotBox *box,int angle,int zoom,int pan_x,int pan_y,
                        BoxColumn *columns,int *visible)
{
    int s=Box_Sin(angle),c=Box_Cos(angle);
    int half_w=box->width/2,half_d=box->depth/2;
    /* The camera stays 3.3 box heights away. Scaled so the front face, head
       on and not zoomed, is 116 rows tall. */
    int distance=box->height*420/128;
    int focal=116*(distance-half_d)/box->height*zoom>>8;
    int sx[4],iz[4],f,x;
    const int px[4]={-half_w,box->width-half_w,box->width-half_w,-half_w};
    const int pz[4]={-half_d,-half_d,box->depth-half_d,box->depth-half_d};
    for(f=0;f<4;f++) {
        int rx=(px[f]*c-pz[f]*s)>>6,z=(distance<<8)+((px[f]*s+pz[f]*c)>>6); /* Q8 */
        sx[f]=((120+pan_x)<<8)+focal*rx/(z>>8);
        iz[f]=(1<<30)/z;
    }
    for(x=0;x<240;x++){columns[x].texels=0;columns[x].top=columns[x].bottom=BOX_CENTRE;columns[x].flat=BOX_BACKGROUND;}
    for(f=0;f<4;f++) {
        int next=(f+1)&3,across=f&1?box->depth:box->width;
        int left=sx[f],right=sx[next],span=right-left,first,last,diz,duz;
        long long iz_at,uz_at;
        visible[f]=span>0;
        if(span<=0) continue;
        first=(left+127)>>8; last=(right+127)>>8; /* columns whose centre is inside */
        if(first<0) first=0;
        if(last>240) last=240;
        /* 1/z and u/z are straight lines across the screen: perspective correct. */
        diz=(int)(((long long)(iz[next]-iz[f])<<16)/span);      /* per Q8 step */
        duz=(int)(((long long)across*iz[next]<<16)/span);
        iz_at=((long long)iz[f]<<16)+(long long)diz*((first<<8)+128-left);
        uz_at=(long long)duz*((first<<8)+128-left);
        for(x=first;x<last;x++,iz_at+=(long long)diz<<8,uz_at+=(long long)duz<<8) {
            BoxColumn *column=&columns[x];
            int w=(int)(iz_at>>16),u=(int)(uz_at>>16)/w;
            int rows_q8=(focal*box->height*w)>>14;              /* column height */
            int top=((BOX_CENTRE+pan_y)<<8)-rows_q8/2,step=(int)(((unsigned)box->height<<24)/rows_q8);
            int y0=(top+127)>>8,y1=(top+rows_q8+127)>>8;
            if(u<0) u=0;
            if(u>=across) u=across-1;
            column->v=(int)((long long)step*((y0<<8)+128-top)>>8);
            column->step=step;
            if(y0<0){column->v+=-y0*step;y0=0;}
            if(y1>BOX_ROWS) y1=BOX_ROWS;
            column->top=y0; column->bottom=y1;
            column->texels=box->face[f]?box->face[f]+u*box->height:0;
            column->flat=f&1?BOX_FIRST_ODD:BOX_FIRST_EVEN;
        }
    }
}
/* 8-bit VRAM takes 16-bit writes only, so columns are drawn two at a time. */
static inline unsigned Box_Texel(const BoxColumn *c,int y,int *v)
{
    unsigned index=c->flat;
    if(y<c->top || y>=c->bottom) return BOX_BACKGROUND;
    if(c->texels){index=c->texels[*v>>16];*v+=c->step;}
    return index;
}
static void SLOT_FAST Box_Draw(uint16_t *page,const BoxColumn *columns)
{
    const uint16_t blank=BOX_BACKGROUND|BOX_BACKGROUND<<8;
    int x,y;
    for(x=0;x<240;x+=2) {
        const BoxColumn *a=&columns[x],*b=&columns[x+1];
        uint16_t *out=page+x/2;
        int top=a->top<b->top?a->top:b->top,bottom=a->bottom>b->bottom?a->bottom:b->bottom;
        int both=a->top>b->top?a->top:b->top,end=a->bottom<b->bottom?a->bottom:b->bottom;
        int va=a->v,vb=b->v;
        if(!a->texels || !b->texels || both>=end) both=end=bottom;
        for(y=0;y<top;y++,out+=120) *out=blank;
        for(;y<both;y++,out+=120){unsigned lo=Box_Texel(a,y,&va);*out=lo|Box_Texel(b,y,&vb)<<8;}
        {   /* the bulk: both columns textured, no tests per pixel */
            const unsigned char *ta=a->texels,*tb=b->texels;int sa=a->step,sb=b->step;
            for(;y<end;y++,out+=120){*out=ta[va>>16]|tb[vb>>16]<<8;va+=sa;vb+=sb;}
        }
        for(;y<bottom;y++,out+=120){unsigned lo=Box_Texel(a,y,&va);*out=lo|Box_Texel(b,y,&vb)<<8;}
        for(;y<BOX_ROWS;y++,out+=120) *out=blank;
    }
}
