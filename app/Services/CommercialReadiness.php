<?php
namespace App\Services;
use App\Models\{Product,Variant,MediaAsset};
use Illuminate\Support\Facades\Storage;
use Illuminate\Validation\ValidationException;
class CommercialReadiness{
 public static function approvedImage(?int $id):bool{
  if(!$id)return false;
  $asset=MediaAsset::whereKey($id)->where('status','published')->whereIn('mime',['image/jpeg','image/png','image/webp'])->first();
  return $asset!==null&&Storage::disk('local')->exists($asset->path);
 }
 public static function variantMissing(array $v):array{
  $required=['form','form_ar','grade','description','description_ar','specifications','specifications_ar','packaging','packaging_ar'];
  $missing=array_values(array_filter($required,fn($key)=>empty($v[$key])||(is_string($v[$key])&&trim($v[$key])==='')));
  if(!self::approvedImage(isset($v['media_asset_id'])?(int)$v['media_asset_id']:null))$missing[]='approved form photograph';
  return $missing;
 }
 public static function productMissing(Product $product,array $changes=[]):array{
  $data=array_replace($product->getAttributes(),$changes);
  $required=['name','name_ar','botanical_name','description','description_ar','origin'];
  $missing=array_values(array_filter($required,fn($key)=>empty($data[$key])||trim((string)$data[$key])===''));
  if(!self::approvedImage(isset($data['media_asset_id'])?(int)$data['media_asset_id']:null))$missing[]='approved product photograph';
  $forms=$product->variants()->get();
  if($forms->isEmpty())$missing[]='commercial forms';
  foreach($forms as $form)if($form->status!=='published'||self::variantMissing($form->toArray()))$missing[]='complete form: '.$form->form;
  return $missing;
 }
 public static function enforce(array $missing):void{
  if($missing)throw ValidationException::withMessages(['status'=>'Publication requires: '.implode(', ',$missing).'.']);
 }
}
