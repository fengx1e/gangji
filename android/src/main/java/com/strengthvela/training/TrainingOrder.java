package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import java.util.ArrayList;
import java.util.List;

/** Stable row IDs in performance order. L/R pairs and drops stay in the same turn. */
final class TrainingOrder {
    final List<JSONArray> rows=new ArrayList<>();
    final JSONObject rounds=new JSONObject();
    final JSONArray sequence=new JSONArray();
    TrainingOrder(Workout w) {
        for(int start=0;start<w.moves.length();){
            int end=start+1;
            String link=w.moves.optJSONObject(start).optString("circuit");
            while(!link.isEmpty() && end<w.moves.length() && link.equals(w.moves.optJSONObject(end).optString("circuit"))) end++;
            int[] cursor=new int[end-start];
            boolean more=true;
            while(more){
                more=false;
                int round=rows.size()+1;
                for(int i=start;i<end;i++){
                    JSONArray items=w.moves.optJSONObject(i).optJSONArray("sets");
                    int j=cursor[i-start];
                    if(j>=items.length())continue;
                    do {
                        JSONArray row=items.optJSONArray(j++);
                        rows.add(row);
                        if(end-start>1) Wire.put(rounds,String.valueOf(row.optInt(0)),round);
                        if(j>=items.length())break;
                        int next=items.optJSONArray(j).optInt(0);
                        if(!"drop".equals(w.typeOf(next)) && !("L".equals(w.sideOf(row.optInt(0))) && "R".equals(w.sideOf(next))))break;
                    }while(true);
                    cursor[i-start]=j;
                    more|=j<items.length();
                }
            }
            start=end;
        }
        if(rounds.length()>0)for(JSONArray row:rows)sequence.put(row.optInt(0));
    }

    int next(int after){
        boolean passed=after==0;
        int first=0;
        for(JSONArray row:rows){
            int id=row.optInt(0);
            if (id==after){passed=true;continue;}
            if(row.optInt(3)!=0)continue;
            if(first==0)first=id;
            if(passed)return id;
        }
        return first;
    }

    static boolean reorder(Workout w,int index,int dir){
        if(dir!=-1&&dir!=1)return false;
        List<List<JSONObject>> blocks=new ArrayList<>();
        String prev="";
        int from=-1;
        for(int i=0;i<w.moves.length();i++){
            JSONObject g=w.moves.optJSONObject(i);
            String c=g.optString("circuit");
            if(c.isEmpty()||!prev.equals(c))blocks.add(new ArrayList<>());
            prev=c;
            blocks.get(blocks.size()-1).add(g);
            if(i==index)from=blocks.size()-1;
        }
        if(from<0||from+dir<0||from+dir>=blocks.size())return false;
        java.util.Collections.swap(blocks,from,from+dir);
        w.moves=new JSONArray();
        for(List<JSONObject> block:blocks)for(JSONObject group:block)w.moves.put(group);
        return true;
    }
}
