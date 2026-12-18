// Offline capacitor-bank transient. All terminal quantities are simulated.
// Implicit midpoint integration with unilateral constraints on the three rectifiers.
#include <algorithm>
#include <array>
#include <cmath>
using std::max;
using std::min;
static inline double sq(double x){return x*x;}
constexpr double hz=130000, rf=.27;
constexpr int count=520;

// Only the guarded entry point attaches the external, independently sensed model.
// Retain the historical fixed-time solver and its ABI as the control.
template<bool guarded, bool transfer=false>
static int simulate(const double *input, const double *p, int samples, double *out, double *trace){
    if(samples<8 || samples>512) return 1;
    const double vin=input[0], load=input[1], lh=input[2]*1e-3*p[4]/3.2;
    const int delay=static_cast<int>(input[3]+p[7]), mode=static_cast<int>(p[6]);
    const double ca=p[0]*1e-6, cb=p[1]*1e-6, rd=p[2], lf=p[3]*1e-3, vf=p[5];
    const double g=p[10], bias=p[11], r=load+.8, threshold=p[12], clamp=p[13];
    if(ca<=0 || cb<0 || rd<=0 || lf<=0 || lh<=0 || load<=0 || clamp<=0) return 2;
    double b=input[4], c=b, i=p[8], j=std::sqrt(p[9]/load);
    const double dt=1/(hz*samples), q=dt/2, f=q/(lf+q*rf), k=q/(lh+q*r);
    // Each physical storage node has its own bleeder. The unsplit control
    // passes the original parallel combination in g.
    const double gd=cb>0?p[14]:0;
    // A separate discharge branch at BANK_D is a model option only. Recompute
    // the implicit capacitor companion when it switches, without losing charge.
    double ce=cb+q*gd, decay=cb>0?(cb-q*gd)/ce:1;
    double h=cb>0 ? q/(rd+q/ce) : 0;
    double local=0, localLoss=0, localPeak=0;
    // Optional external interruption experiment. All legacy runs leave the switches inactive.
    // Trip at t=0. Times are separate end-to-end delays, rounded up to a substep.
    const auto ticks=[&](double us){return static_cast<int>(std::ceil(us*1e-6/dt-1e-10));};
    const int never=count*samples+1;
    int open=guarded?never:ticks(p[15]), stop=guarded?never:ticks(p[16]), divert=guarded?never:ticks(p[17]);
    int detected=-1, cause=0, bankAction=never;
    double after=0, afterOpen=0;
    const double dump=p[18], fly=p[19];
    double freeLoss=0, dumped=0, dumpPeak=0, flyPeak=0, breakV=0, breakI=0;
    auto energy=[&](){return .5*(ca*b*b+cb*c*c+lf*i*i+lh*j*j);};
    const double initial=energy(),target=min(3.,std::sqrt(230./load));
    double maxV=b,minV=b,maxC=c,minC=c,maxI=i,maxJ=j,peak=0,sliding=0,moving=0;
    double source=0,device=0,other=0,clipped=0,damping=0,returned=0,pd=0,back=0,diode=0;
    double loop=0,tail=0,worstError=0,ibank=0,ic35=0,ic36=0,crest=0;
    int first=-1,idx=0;
    std::array<double,512> history{};
    double leadLoss=0, bleedLoss=0, maxSeries=0, mixed=p[9], runningDelta=0;
    int bypassed=-1;
    for(int t=0;t<count;t++){
        if(first<0 && (b>threshold || i>4 || j>3.2 || j*j*load>300 || b<0)) first=t;
        const bool active=t>=delay && first<0;
        const double measured=mode==2?0:b;
        const double err=target*r-measured;
        if(active) loop=std::clamp(loop+.00005*err,-.5,.5);
        const double ref=std::clamp(target+.025*err+loop,0.,3.);
        const double limit=vin*3.5*.87;
        double drive=active?std::clamp(measured+.4*i+85*(ref-i),0.,limit):0;
        if(mode==1) drive=0;
        if(mode==3 || mode==4) drive=(mode==3 || first<0 || t<first+4)?limit:0;
        if constexpr(guarded){
            if(p[28]>=0 && t>=p[28]) drive=limit; // inject stuck drive after a normal interval
        }
        double cycle=0;
        for(int a=0;a<samples;a++){
            // Eliminate the linear branch currents. Endpoint KCL is monotone in OUT_P.
            const int n=t*samples+a;
            if constexpr(guarded){
                // Digital twin of an independent latched detector. Vterminal is the
                // resistive load voltage, beyond the series L, not the bank voltage.
                if(detected<0){
                    if(p[24]==1) cause=1;  // independent loss of permissive
                    else if(p[24]==2 && std::abs(measured-b)>5) cause=7; // independent bus witness
                    else if(j*j*load>=p[20]) cause=2;
                    else if(max(b,c)>=p[21]) cause=3;
                    else if(i>=p[22]) cause=4;
                    else if(std::abs(j)>=p[23]) cause=5;
                    else if(b<=p[25]) cause=6;
                    if(cause){
                        detected=n;
                        open=n+ticks(p[15]);
                        stop=n+ticks(p[16]);
                        divert=n+ticks(p[17]);
                        if(p[26]>0 && cb>0) bankAction=n+ticks(p[27]);
                    }
                }
                if(n==bankAction){
                    local=p[26];
                    ce=cb+q*(gd+local);
                    decay=(cb-q*(gd+local))/ce;
                    h=q/(rd+q/ce);
                }
            }
            const bool cut=n>=open;
            const double shunt=n>=divert?dump:0, total=g+shunt;
            const double inputV=n>=stop?0:drive;
            double base=ca+q*(total+(cut?0:k));
            const double I=i+f*(2*inputV-b-2*rf*i);
            const double J=cut?0:j+k*(b-2*r*j);
            double rhs=(ca-q*total)*b+q*(i-(cut?0:j)-J)+dt*bias;
            const double a0=h*(b-(1+decay)*c), a1=-ce*(decay*c+vf);
            // Start with L1 conducting and D206 off. Solve once for each
            // diode state and check the filter constraint on both branches.
            auto bank=[&](){
                double v=(rhs+q*I-a0)/(base+q*f+h);
                if(I-f*v<0) v=(rhs-a0)/(base+h);
                if(cb>0 && ce*v+a1>h*v+a0){
                    v=(rhs+q*I-a1)/(base+q*f+ce);
                    if(I-f*v<0) v=(rhs-a1)/(base+ce);
                }
                return max(-clamp,v);
            };
            double B, nextJ;
            if constexpr(transfer){
                // Optional external adapter. Wait for a qualified untripped
                // interval before permitting the low-resistance path.
                // Do not assume instantaneous reinsertion after a fault in
                // normal operation. Leave a closed bypass on until isolation.
                const bool permit=(n>=ticks(p[31]) && detected<0) ||
                                  (bypassed>=0 && !cut);
                if(permit && bypassed<0) bypassed=n;
                const double ballast=permit?p[30]:p[29], series=ballast+.02;
                const double feed=cut?0.:1./series, bleed=3./330000.;
                const double jt=j*(1-k*r);
                // Midpoint near-node KCL. The series inductor draws jt+k*u.
                // Eliminate u for each possible freewheel state.
                auto land=[&](double diode_g){
                    const double inv=1./(feed+bleed+k+diode_g);
                    const double slope=feed*(bleed+k+diode_g)*inv;
                    const double intercept=feed*(jt+diode_g*fly)*inv;
                    base=ca+q*(total+slope);
                    rhs=(ca-q*(total+slope))*b+q*i-dt*intercept+dt*bias;
                    B=bank();
                    return (feed*.5*(b+B)-jt-diode_g*fly)*inv;
                };
                double u=land(0.);
                if(u < -fly) u=land(1./.02);
                const double line=feed*(.5*(b+B)-u);
                const double fw=max(0.,(-u-fly)/.02);
                const double jm=jt+k*u;
                if(std::abs(line+fw-bleed*u-jm)>1e-7) return 4;
                nextJ=2*jm-j;
                if(n==open) breakI=j;
                if(cut) breakV=max(b-u,breakV);
                flyPeak=max(flyPeak,fw);
                freeLoss+=dt*fw*(-u);
                leadLoss+=dt*series*sq(line);
                bleedLoss+=dt*bleed*sq(u);
                maxSeries=max(maxSeries,ballast*sq(line));
            } else {
                B=bank();
                nextJ=cut?max(0.,j-2*k*(r*j+fly)):J+k*B;
            }
            const double nextI=max(0.,I-f*B);
            if(cut && !transfer){
                if(n==open) breakI=j;
                breakV=max(b+(j>0?fly:0),breakV);
                flyPeak=max(flyPeak,j);
                // Last step may end at zero current. Charge any small
                // end-step integration remainder to the commutation path.
                freeLoss+=.5*lh*(j*j-nextJ*nextJ)-dt*r*sq(.5*(j+nextJ));
            }
            const double Q=cb>0?max(h*B+a0,ce*B+a1):0;
            const double C=cb>0?decay*c+Q/ce:B;
            const double midB=(b+B)*.5, midI=(i+nextI)*.5, midJ=(j+nextJ)*.5;
            const double drop=midB-(c+C)*.5;
            const double qR=cb>0?dt*drop/rd:0;
            const double qD=Q-qR, q8=base*B+Q-q*nextI-rhs;
            if(qD< -1e-13 || q8< -1e-13 || (B> -clamp && std::abs(q8)>1e-13) ||
               (cb>0 && B-C>vf+1e-7) || !std::isfinite(B+C+nextI+nextJ)) return 3;
            source+=dt*inputV*midI;
            dumped+=dt*shunt*sq(midB);
            if constexpr(guarded){
                const double power=local*sq((c+C)*.5);
                localLoss+=dt*power;
                localPeak=max(localPeak,power);
            }
            dumpPeak=max(dumpPeak,shunt*sq(midB));
            const double watt=load*sq(midJ);
            if constexpr(transfer){
                runningDelta+=(watt-(t?history[a]:p[9]))/samples;
                mixed=max(mixed,p[9]+runningDelta);
            }
            cycle+=watt/samples;
            moving+=(watt-history[a])/samples;
            history[a]=watt;
            if(t || a==samples-1) sliding=max(sliding,moving);
            device+=dt*watt;
            if constexpr(guarded){
                if(detected>=0) after+=dt*watt;
                if(cut) afterOpen+=dt*watt;
            }
            other+=dt*(gd*sq(.5*(c+C))+rf*sq(midI)+.8*sq(midJ)+(g*midB-bias)*midB);
            damping+=drop*qR;
            clipped-=midB*q8;
            returned+=drop*qD;
            diode=max(diode,qD/dt);
            back=max(back,q8/dt);
            pd=max(pd,drop*qR/dt);
            ibank=max(ibank,std::abs(drop));
            ic35=max(ic35,std::abs(Q/dt));
            ic36=max(ic36,std::abs((B-b)*ca/dt));
            crest=max(crest,load*sq(nextJ));
            b=B; c=C; i=nextI; j=nextJ;
            maxV=max(b,maxV); minV=min(b,minV); maxC=max(c,maxC); minC=min(c,minC);
            maxI=max(i,maxI); maxJ=max(std::abs(j),maxJ);
        }
        if(cycle>peak){peak=cycle;idx=t+1;}
        if(t>=455) tail+=cycle/65;
        const double residual=initial+source-energy()-device-other-clipped-returned-damping-dumped-freeLoss-localLoss-leadLoss-bleedLoss;
        worstError=max(worstError,std::abs(residual));
        if(trace){
            double row[]={double(t+1),(t+1)*1e6/hz,b,c,i,j,cycle,source*1000,device*1000,
                          damping*1000,clipped*1000,returned*1000,energy()*1000,other*1000,residual*1e6};
            double *dst=trace+t*(guarded?17:15);
            std::copy(row,row+15,dst);
            if constexpr(guarded){dst[15]=(dumped+localLoss)*1000; dst[16]=freeLoss*1000;}
        }
    }
    double res[]={peak,sliding,maxV,minV,maxC,minC,maxI,maxJ,tail,double(first),double(idx),
        initial*1000,source*1000,device*1000,damping*1000,clipped*1000,returned*1000,other*1000,energy()*1000,
        worstError*1e6,pd,ibank,diode,back,ic35,ic36,crest,
        freeLoss*1000,dumped*1000,dumpPeak,flyPeak,breakV,breakI,b,c,j};
    std::copy(res,res+36,out);
    if constexpr(guarded){
        auto us=[&](int n){return n>=0 && n<never?n*dt*1e6:-1.;};
        double events[]={us(detected),double(cause),us(open),us(stop),us(divert),after*1000,afterOpen*1000};
        std::copy(events,events+7,out+36);
        out[43]=localLoss*1000;
        out[44]=localPeak;
        out[45]=us(bankAction);
        out[46]=i;
        if constexpr(transfer){
            out[47]=mixed;
            out[48]=us(bypassed);
            out[49]=leadLoss*1000;
            out[50]=bleedLoss*1000;
            out[51]=maxSeries;
        }
    }
    return 0;
}

extern "C" int solve(const double *in,const double *p,int samples,double *out,double *trace){
    return simulate<false>(in,p,samples,out,trace);
}
extern "C" int guarded_solve(const double *in,const double *p,int samples,double *out,double *trace){
    return simulate<true>(in,p,samples,out,trace);
}
extern "C" int transfer_solve(const double *in,const double *p,int samples,double *out,double *trace){
    return simulate<true,true>(in,p,samples,out,trace);
}
