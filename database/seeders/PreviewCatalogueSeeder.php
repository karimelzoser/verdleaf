<?php
namespace Database\Seeders;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use App\Models\{Product,Variant};
class PreviewCatalogueSeeder extends Seeder{
 public function run():void{
  $data=json_decode(file_get_contents(database_path('data/preview-catalogue.json')),true,512,JSON_THROW_ON_ERROR);
  if(count($data['products'])!==44)throw new \RuntimeException('Unexpected reference catalogue inventory.');
  DB::transaction(function()use($data){
   foreach($data['products'] as $record){
    $attributes=array_intersect_key($record,array_flip(['name','name_ar','botanical_name','category','description','description_ar','applications','aliases','source_url']));
    $p=Product::where('slug',$record['slug'])->first();
    if(!$p){
     $alternate=Product::where('name',$record['name'])->first();
     if($alternate){$this->command?->warn('Existing alternate slug needs manual reconciliation: '.$record['slug']);continue;}
     $p=Product::create($attributes+['slug'=>$record['slug'],'status'=>'draft']);
    }
    if($p->status!=='draft'||$p->reviewed_at!==null)continue;
    // Fill absent metadata only. Preserve all existing editorial work and approval status.
    $updates=[];
    foreach($attributes as $key=>$value)if($p->{$key}===null||$p->{$key}===''||$p->{$key}===[])$updates[$key]=$value;
    if($updates)$p->update($updates);
    foreach($record['forms'] as $form){
     $variant=$p->variants()->where('form',$form)->first();
     if(!$variant){
      $sku='REF-'.strtoupper(Str::slug($record['slug'].'-'.$form));
      $variant=Variant::firstOrCreate(['sku'=>$sku],['product_id'=>$p->id,'form'=>$form,'status'=>'draft']);
     }
     if($variant->product_id!==$p->id||$variant->status!=='draft')continue;
     $details=$record['variant_details'][$form]??[];
     $changes=[];
     foreach($details as $key=>$value)if(in_array($key,['form_ar','description','description_ar','specifications','specifications_ar'],true)&&($variant->$key===null||$variant->$key===''||$variant->$key===[]))$changes[$key]=$value;
     if($changes)$variant->update($changes);
    }
   }
  });
  $this->command?->info('Reference catalogue seeded as drafts; no commercial grades, certificates or stock claims approved.');
 }
}