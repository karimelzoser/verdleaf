<?php
namespace Tests\Feature;
use Tests\TestCase;
use Illuminate\Foundation\Testing\RefreshDatabase;
class ReleaseCheckTest extends TestCase{
 use RefreshDatabase;
 public function test_development_environment_cannot_pass_release_check():void{
  config(['verdleaf.preview'=>true,'app.debug'=>true,'app.url'=>'http://localhost']);
  $this->artisan('verdleaf:release-check')->expectsOutput('Release prerequisites incomplete.')->assertExitCode(1);
 }
}