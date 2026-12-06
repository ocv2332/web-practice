<?php

declare(strict_types=1);

use Cinema\Domain\Pagination;
use Cinema\Repository\MovieRepositoryInterface;
use Cinema\Service\MovieService;
use PHPUnit\Framework\TestCase;

final class MovieServiceTest extends TestCase
{
    public function testFindsMovieAndPassesFiltersAndPaginationToRepository(): void
    {
        $film = ['id' => 1, 'title' => 'Северный сигнал'];
        $repository = $this->createMock(MovieRepositoryInterface::class);
        $repository->method('genres')->willReturn(['Фантастика']);
        $repository->expects(self::once())->method('search')
            ->with('Северный', 'Фантастика', self::equalTo(new Pagination(2, 1)))
            ->willReturn([$film]);
        $repository->expects(self::once())->method('count')->with('Северный', 'Фантастика')->willReturn(3);

        $result = (new MovieService($repository))->catalog(' Северный ', 'Фантастика', '2', '1');

        self::assertSame([$film], $result['movies']);
        self::assertSame(3, $result['lastPage']);
        self::assertSame(1, $result['pagination']->offset());
        self::assertNull($result['featured']);
    }

    public function testReturnsEmptyResult(): void
    {
        $repository = $this->createStub(MovieRepositoryInterface::class);
        $repository->method('genres')->willReturn([]);
        $repository->method('search')->willReturn([]);
        $repository->method('count')->willReturn(0);

        $result = (new MovieService($repository))->catalog('Несуществующий фильм', '');

        self::assertSame([], $result['movies']);
        self::assertSame(1, $result['lastPage']);
        self::assertNull($result['featured']);
    }

    public function testRejectsInvalidIdBeforeAccessingRepository(): void
    {
        $repository = $this->createMock(MovieRepositoryInterface::class);
        $repository->expects(self::never())->method('findById');
        $service = new MovieService($repository);

        self::assertNull($service->find('abc'));
        self::assertNull($service->find('0'));
    }

    public function testPropagatesRepositoryErrorToCentralHandler(): void
    {
        $repository = $this->createStub(MovieRepositoryInterface::class);
        $repository->method('findById')->willThrowException(new PDOException('Database unavailable'));

        $this->expectException(PDOException::class);
        (new MovieService($repository))->find('1');
    }

    public function testRejectsInvalidPaginationBeforeAccessingRepository(): void
    {
        $repository = $this->createMock(MovieRepositoryInterface::class);
        $repository->expects(self::never())->method('genres');

        $this->expectException(InvalidArgumentException::class);
        (new MovieService($repository))->catalog('', '', '1', '51');
    }
}
