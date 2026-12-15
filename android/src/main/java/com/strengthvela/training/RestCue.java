package com.strengthvela.training;

import android.content.Context;
import android.media.RingtoneManager;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.speech.tts.TextToSpeech;

/** Runs on the Training handler. Compare the exact deadline before playing any local cue. */
final class RestCue {
    private String pending="";
    private long due;
    private TextToSpeech voice;
    private boolean ready;
    void update(Context app, Workout w, String mode,long now) {
        String key=w.session+"/"+w.restToken;
        if(!w.active()||w.restToken==0||mode.equals("none")){ pending="";return; }
        if(w.restUntil>now) {
            if(mode.equals("voice")&&voice==null) voice=new TextToSpeech(app,status -> ready=status==TextToSpeech.SUCCESS);
            pending=key;due=w.restUntil;return;
        }
        if(!pending.equals(key)||w.restUntil!=due||now-due>5000)return;
        pending="";
        if(mode.equals("sound")||mode.equals("both")||mode.equals("voice")&&!ready){
            var r=RingtoneManager.getRingtone(app,RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION));
            if(r!=null)r.play();
        }
        if(mode.equals("buzz")||mode.equals("both")){
            Vibrator vibrator=app.getSystemService(Vibrator.class);
            if(vibrator!=null)vibrator.vibrate(VibrationEffect.createOneShot(350,VibrationEffect.DEFAULT_AMPLITUDE));
        }
        if(mode.equals("voice")&&ready)voice.speak("休息结束",TextToSpeech.QUEUE_FLUSH,null,key);
    }
}
