<?php
namespace App\Http\Controllers;
use App\Models\Variant;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\{DB,Validator};
class CommercialFormImport {
 const FIELDS=['sku','form_ar','grade','description','description_ar','specifications','specifications_ar','packaging','packaging_ar'];
 const ARRAYS=['specifications','specifications_ar','packaging','packaging_ar'];
 private function admin(Request $r){abort_unless($r->user()?->role==='admin',403);}
 private function snapshot(Variant $v):string{return hash('sha256',json_encode($v->getAttributes(),JSON_UNESCAPED_UNICODE|JSON_THROW_ON_ERROR));}
 public function index(Request $r){$this->admin($r);return view('admin.form-import',['rows'=>$r->session()->get('form_import',[])]);}
 public function export(Request $r){
  $this->admin($r);
  return response()->streamDownload(function(){
   $out=fopen('php://output','w');fputcsv($out,self::FIELDS,',','"','');
   Variant::with('product')->orderBy('id')->chunkById(100,function($variants)use($out){
    foreach($variants as $v){
     if($v->status!=='draft'||$v->product?->status!=='draft')continue;
     $row=[];foreach(self::FIELDS as $key){$value=$v->$key;$s=is_array($value)?implode("\n",$value):(string)$value;if(preg_match('/^[\s]*[=+\-@]/u',$s))$s="'".$s;$row[]=$s;}fputcsv($out,$row,',','"','');
    }
   });fclose($out);
  },'verdleaf-draft-commercial-forms.csv',['Content-Type'=>'text/csv; charset=UTF-8','Cache-Control'=>'private, no-store']);
 }
 public function preview(Request $r){
  $this->admin($r);$r->session()->forget('form_import');$r->validate(['file'=>'required|file|mimes:csv,txt|max:2048']);
  $h=fopen($r->file('file')->getRealPath(),'rb');$rows=[];$seen=[];$errors=[];$n=1;
  try{
   $header=fgetcsv($h,0,',','"','');$header=array_map(fn($x)=>trim((string)$x),$header?:[]);if(isset($header[0]))$header[0]=preg_replace('/^\xEF\xBB\xBF/','',$header[0]);
   if($header!==self::FIELDS)return back()->withErrors(['file'=>'Use the exact commercial-form CSV header.']);
   while(($line=fgetcsv($h,0,',','"',''))!==false){
    $n++;if($n>501){$errors[]='Maximum 500 rows.';break;}
    if($line===[null])continue;
    if(count($line)!==count(self::FIELDS)){$errors[]="Row $n: wrong column count.";continue;}
    $d=array_combine(self::FIELDS,array_map(fn($x)=>trim((string)$x),$line));
    $validator=Validator::make($d,['sku'=>'required|string|max:100','form_ar'=>'nullable|string|max:100','grade'=>'nullable|string|max:100','description'=>'nullable|string|max:3000','description_ar'=>'nullable|string|max:3000','specifications'=>'nullable|string|max:10000','specifications_ar'=>'nullable|string|max:10000','packaging'=>'nullable|string|max:5000','packaging_ar'=>'nullable|string|max:5000']);
    if($validator->fails()||isset($seen[$d['sku']])){$errors[]="Row $n: invalid fields or duplicate SKU.";continue;}
    $seen[$d['sku']]=true;$v=Variant::with('product')->where('sku',$d['sku'])->first();
    if(!$v||$v->status!=='draft'||$v->product?->status!=='draft'){$errors[]="Row $n: SKU is missing or not a draft record.";continue;}
    $changes=[];foreach(array_slice(self::FIELDS,1) as $key){if($d[$key]==='')continue;$value=in_array($key,self::ARRAYS,true)?array_values(array_filter(array_map('trim',preg_split('/\r?\n/',$d[$key])),fn($x)=>$x!=='')):$d[$key];if($value!==$v->$key)$changes[$key]=$value;}
    if($changes)$rows[]=['id'=>$v->id,'sku'=>$v->sku,'name'=>$v->product->name,'form'=>$v->form,'snapshot'=>$this->snapshot($v),'changes'=>$changes];
   }
  }finally{fclose($h);}
  if($errors)return back()->withErrors(['file'=>implode(' ',array_slice($errors,0,20))]);
  if(!$rows)return back()->with('message','No changes found; no records updated.');
  $r->session()->put('form_import',$rows);return back()->with('message','Dry run passed; no records updated.');
 }
 public function commit(Request $r){
  $this->admin($r);$r->validate(['confirmed'=>'accepted']);$rows=$r->session()->get('form_import',[]);abort_unless($rows,422);
  DB::transaction(function()use($rows){
   foreach($rows as $row){$v=Variant::with('product')->lockForUpdate()->findOrFail($row['id']);abort_if($v->status!=='draft'||$v->product?->status!=='draft'||$this->snapshot($v)!==$row['snapshot'],409,'A record changed since validation. Repeat the dry run.');$v->update($row['changes']);}
  });
  $r->session()->forget('form_import');return back()->with('message',count($rows).' draft commercial forms updated. Nothing published.');
 }
}
