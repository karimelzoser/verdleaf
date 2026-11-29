<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
class MediaAsset extends Model {
 protected $fillable=['path','mime','alt','credit','source_url','license_url','status'];
}