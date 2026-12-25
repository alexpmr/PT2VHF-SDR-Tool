/* Biblioteca falsa da SDRplay para os testes: mesmas estruturas do documento
   "SDRplay API Specification" v3.15 e mesmo contrato de chamadas. O comportamento
   é escolhido por fake_setup(); nenhum hardware é usado. */
#include <math.h>
#include <pthread.h>
#include <stddef.h>
#include <string.h>
#include <unistd.h>

typedef unsigned char u8;
typedef struct { char SerNo[64]; u8 hwVer; int tuner; int rspDuoMode; u8 valid; double rspDuoSampleFreq; void *dev; } DeviceT;
typedef struct { double fsHz; u8 syncUpdate, reCal; } FsFreqT;
typedef struct { unsigned sampleNum, period; } SyncUpdateT;
typedef struct { u8 g, r, f; } ResetFlagsT;
typedef struct { u8 a, b; } Rsp1aParamsT;
typedef struct { u8 a; } Rsp2ParamsT;
typedef struct { int a; } RspDuoParamsT;
typedef struct { u8 hdr, bias; int ant; u8 n1, n2; } RspDxParamsT;
typedef struct { double ppm; FsFreqT fsFreq; SyncUpdateT syncUpdate; ResetFlagsT resetFlags; int mode; unsigned samplesPerPkt;
                 Rsp1aParamsT p1a; Rsp2ParamsT p2; RspDuoParamsT duo; RspDxParamsT dx; } DevParamsT;
typedef struct { float curr, max, min; } GainValuesT;
typedef struct { int gRdB; u8 LNAstate, syncUpdate; int minGr; GainValuesT gainVals; } GainT;
typedef struct { double rfHz; u8 syncUpdate; } RfFreqT;
typedef struct { u8 dcCal, speedUp; int trackTime, refreshRateTime; } DcOffsetTunerT;
typedef struct { int bwType, ifType, loMode; GainT gain; RfFreqT rfFreq; DcOffsetTunerT dc; } TunerParamsT;
typedef struct { u8 DCenable, IQenable; } DcOffsetT;
typedef struct { u8 enable, decimationFactor, wideBandSignal; } DecimationT;
typedef struct { int enable, setPoint; unsigned short attack, decay, delay, threshold; int syncUpdate; } AgcT;
typedef struct { DcOffsetT dcOffset; DecimationT decimation; AgcT agc; int adsbMode; } ControlParamsT;
typedef struct { TunerParamsT tuner; ControlParamsT ctrl; int tail[16]; } RxChannelT;
typedef struct { DevParamsT *dev; RxChannelT *a, *b; } DeviceParamsT;
typedef struct { unsigned first; int gr, rf, fs; unsigned num; } StreamCbParamsT;
typedef void (*StreamCb)(short *, short *, StreamCbParamsT *, unsigned, unsigned, void *);
typedef void (*EventCb)(int, int, void *, void *);
typedef struct { StreamCb a, b; EventCb ev; } CallbackFnsT;

static int hw, ndev, open_err, hang_ms, refuse, duo_mode;
static float version = 3.15f;
static int opened, locked, selected, streaming, updates, acks, last_reason;
static DevParamsT dev;
static RxChannelT ch;
static DeviceParamsT params = { &dev, &ch, 0 };
static CallbackFnsT cbs;
static pthread_t th;
static volatile int run;

void fake_setup(int hw_, int ndev_, int open_err_, float version_, int hang_ms_, int duo_mode_) {
    hw = hw_; ndev = ndev_; open_err = open_err_; version = version_; hang_ms = hang_ms_; duo_mode = duo_mode_;
    opened = locked = selected = streaming = updates = acks = last_reason = refuse = 0;
    memset(&dev, 0, sizeof dev); memset(&ch, 0, sizeof ch);
    dev.fsFreq.fsHz = 2e6; ch.tuner.gain.gRdB = 50; ch.tuner.gain.minGr = 20; ch.tuner.loMode = 1;
    ch.ctrl.decimation.decimationFactor = 1; ch.ctrl.agc.enable = 2; ch.ctrl.agc.setPoint = -60;
}
void fake_refuse(int n) { refuse = n; }
int fake_state(int what) {
    int v[] = { opened, locked, selected, streaming, updates, acks, last_reason };
    return v[what];
}
double fake_param(int what) {
    double v[] = { dev.fsFreq.fsHz, dev.ppm, ch.tuner.bwType, ch.tuner.ifType, ch.tuner.rfFreq.rfHz, ch.tuner.gain.gRdB,
                   ch.tuner.gain.LNAstate, ch.ctrl.decimation.enable, ch.ctrl.decimation.decimationFactor,
                   ch.ctrl.agc.enable, ch.ctrl.agc.setPoint, ch.tuner.loMode, ch.tuner.gain.minGr };
    return v[what];
}
size_t fake_offset(int what) {
    size_t v[] = { sizeof(DeviceT), offsetof(DeviceT, dev), offsetof(DevParamsT, samplesPerPkt), sizeof(TunerParamsT),
                   sizeof(ControlParamsT), offsetof(RxChannelT, ctrl), offsetof(ControlParamsT, agc),
                   offsetof(TunerParamsT, rfFreq), offsetof(DevParamsT, mode) };
    return v[what];
}
void fake_event(int id) { cbs.ev(id, 1, 0, 0); }

int sdrplay_api_Open(void) { if (hang_ms) usleep(hang_ms * 1000); if (open_err) return open_err; opened++; return 0; }
int sdrplay_api_Close(void) { opened--; return 0; }
int sdrplay_api_ApiVersion(float *v) { *v = version; return 0; }
int sdrplay_api_LockDeviceApi(void) { locked++; return 0; }
int sdrplay_api_UnlockDeviceApi(void) { locked--; return 0; }
const char *sdrplay_api_GetErrorString(int e) { return e == 5 ? "sdrplay_api_RfUpdateError" : "sdrplay_api_Fail"; }
int sdrplay_api_GetDevices(DeviceT *d, unsigned *n, unsigned max) {
    unsigned i;
    for (i = 0; i < (unsigned)ndev && i < max; i++) {
        memset(&d[i], 0, sizeof d[i]);
        strcpy(d[i].SerNo, i ? "SEGUNDO" : "PRIMEIRO");
        d[i].hwVer = hw; d[i].tuner = hw == 3 ? 3 : 1; d[i].rspDuoMode = hw == 3 ? duo_mode : 0; d[i].valid = 1;
    }
    *n = i;
    return 0;
}
int sdrplay_api_SelectDevice(DeviceT *d) {
    if (!locked || selected || (hw == 3 && (d->tuner != 1 || d->rspDuoMode != 1))) return 1;
    d->dev = &dev; selected = d->SerNo[0] == 'S' ? 2 : 1; return 0;
}
int sdrplay_api_ReleaseDevice(DeviceT *d) { if (d->dev != &dev || streaming) return 1; selected = 0; return 0; }
int sdrplay_api_GetDeviceParams(void *h, DeviceParamsT **p) { if (h != &dev) return 10; *p = &params; return 0; }
int sdrplay_api_Update(void *h, int tuner, unsigned why, unsigned ext) {
    if (h != &dev || tuner != 1 || ext) return 2;
    if (why == 0x4000000) { acks++; return 0; }
    if (refuse) { refuse--; return 5; }
    updates++; last_reason = (int)why; return 0;
}
/* Tom 100 kHz acima do centro, na taxa já decimada, em pacotes de tamanho irregular. */
static void *stream(void *ctx) {
    short xi[1344], xq[1344]; double ph = 0, rate = dev.fsFreq.fsHz / ch.ctrl.decimation.decimationFactor;
    unsigned first = 0; int k = 0;
    while (run) {
        unsigned n = 1344 - (k++ % 3) * 101, j;
        for (j = 0; j < n; j++) {
            xi[j] = (short)lrint(16384 * cos(ph)); xq[j] = (short)lrint(16384 * sin(ph));
            ph = fmod(ph + 2 * 3.14159265358979 * 100e3 / rate, 2 * 3.14159265358979);
        }
        StreamCbParamsT p = { first, 0, 0, 0, n };
        cbs.a(xi, xq, &p, n, k == 1, ctx);
        first += n; usleep(200);
    }
    return 0;
}
int sdrplay_api_Init(void *h, CallbackFnsT *c, void *ctx) {
    if (h != &dev) return 10;
    if (streaming) return 9;
    cbs = *c; run = streaming = 1; pthread_create(&th, 0, stream, ctx); return 0;
}
int sdrplay_api_Uninit(void *h) { if (!streaming) return 10; run = 0; pthread_join(th, 0); streaming = 0; return 0; }
