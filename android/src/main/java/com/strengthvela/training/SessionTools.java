package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;

/** All compound edits run on an uncommitted copy of the current session. */
final class SessionTools {
    static int rest(Workout w,int id, JSONObject group) {
        JSONObject mark = w.marks.optJSONObject(String.valueOf(id));
        int fallback = group.optInt("rest", w.restSeconds);
        return mark == null ? fallback : mark.optInt("rest",fallback);
    }

    static String apply(Workout w,JSONObject c,JSONObject g) {
        if (c.optLong("rev",-1)!=w.rev) return Workout.CONFLICT;
        if (g==null || !g.optString("key").equals(c.optString("key"))) return Workout.INVALID;
        JSONArray rows=g.optJSONArray("sets");
        int id=c.optInt("id");
        if (id!=0 && w.findGroup(id)!=g) return Workout.CONFLICT;
        String key=String.valueOf(id);
        JSONObject mark=w.marks.optJSONObject(key);
        if (mark==null) mark=new JSONObject();
        switch(c.optString("tool")) {
            case "pounds" -> {
                JSONArray row=w.find(id);
                int lb=Wire.integer(c,"lb",-1);
                if(lb<0||lb>11023||row==null)return Workout.INVALID;
                try {row.put(1,(int)Math.round(lb*.45359237));}
                catch(org.json.JSONException e){return Workout.INVALID;}
                Wire.put(mark,"lb",lb);
            }
            case "move" -> {
                if(!TrainingOrder.reorder(w,c.optInt("index"),c.optInt("dir")))return Workout.INVALID;
            }
            case "circuit" -> {
                int index=c.optInt("index"),count=c.optInt("count");
                if(count<0 || count==1 || index+count>w.moves.length())return Workout.INVALID;
                String link=g.optString("circuit");
                if(count==0) {
                    for(int i=0;i<w.moves.length();i++) if(link.equals(w.moves.optJSONObject(i).optString("circuit")))w.moves.optJSONObject(i).remove("circuit");
                } else {
                    for(int i=index;i<index+count;i++)Wire.put(w.moves.optJSONObject(i),"circuit","c"+w.rev);
                }
                w.selected=w.nextIncomplete(0);
            }
            case "rest" -> {
                int value=Wire.integer(c,"seconds",-2);
                if (value < -1 || value > 900) return Workout.INVALID;
                JSONObject dest=id==0?g:mark;
                if(value<0) dest.remove("rest"); else Wire.put(dest,"rest",value);
            }
            case "fill" -> {
                JSONArray row=w.find(id);
                int kg=Wire.integer(c,"kg",-1),reps=Wire.integer(c,"reps",-1),d=Wire.integer(c,"distance",-1);
                if(row==null || row.optInt(3)!=0 || kg<0 || kg>Workout.MAX_WEIGHT || reps<0 ||
                        reps>Workout.maxCol2(Workout.logOf(g)) || d<0 || d>Workout.MAX_DISTANCE) return Workout.INVALID;
                try {row.put(1,kg);row.put(2,reps);}
                catch(org.json.JSONException e){return Workout.INVALID;}
                if(d>0) Wire.put(mark,"d",d); else mark.remove("d");
            }
            case "ramp" -> {
                JSONArray add=c.optJSONArray("sets"), next=new JSONArray();
                if(add==null || add.length()==0 || add.length()+rows.length()>Workout.MAX_SETS) return Workout.INVALID;
                for(int i=0;i<rows.length();i++) if("warmup".equals(w.typeOf(rows.optJSONArray(i).optInt(0)))) return Workout.CONFLICT;
                for(int i=0;i<add.length();i++){
                    JSONArray pair=add.optJSONArray(i);
                    if(pair==null || pair.optInt(0)<=0 || pair.optInt(0)>Workout.MAX_WEIGHT ||
                        pair.optInt(1)<=0 || pair.optInt(1)>Workout.MAX_REPS) return Workout.INVALID;
                    int fresh=w.nextId++;
                    next.put(Workout.set(fresh,pair.optInt(0),pair.optInt(1),0));
                    Wire.put(w.marks,String.valueOf(fresh),Wire.object("t","warmup"));
                }
                if(rows.optJSONArray(0).optInt(0)==w.selected) w.selected=next.optJSONArray(0).optInt(0);
                for(int i=0;i<rows.length();i++) next.put(rows.optJSONArray(i));
                Wire.put(g,"sets",next);
            }
            default -> {return Workout.INVALID;}
        }
        if(id!=0) Wire.put(w.marks,key,mark);
        return Workout.OK;
    }
}
