<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
class Variant extends Model {
    protected $fillable=['public_document_id','media_asset_id','product_id','sku','form','form_ar','grade','description','description_ar','specifications','specifications_ar','packaging','packaging_ar','status'];
    protected function casts():array{return ['specifications'=>'array','specifications_ar'=>'array','packaging'=>'array','packaging_ar'=>'array'];}
    public function product(){return $this->belongsTo(Product::class);}
    public function scopeVisible($query){return config('verdleaf.preview')?$query->whereIn('status',['draft','published']):$query->where('status','published');}
 public function media(){return $this->belongsTo(MediaAsset::class,'media_asset_id')->where('status','published');}
 public function document(){return $this->belongsTo(PublicDocument::class,'public_document_id')->where('status','published');}
}
